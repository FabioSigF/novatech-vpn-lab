"""O núcleo: move pacotes entre a TUN e o UDP.

Cliente e servidor usam a mesma classe. A diferença está na configuração:
o cliente sabe o endpoint do servidor, e o servidor descobre o do cliente.

    aplicativo -> kernel -> TUN -> [da_tun] -> UDP -> rede
    rede -> UDP -> [da_rede] -> TUN -> kernel -> aplicativo
"""

import selectors
import socket
import time
from ipaddress import IPv4Address

from . import ipv4, protocolo
from .config import Config, Par
from .protocolo import DADOS, KEEPALIVE, Mensagem


class No:
    def __init__(self, config: Config, tun, udp: socket.socket, registro):
        self.config = config
        self.tun = tun
        self.udp = udp
        self.registro = registro
        self.contador = 0
        self.rodando = True
        self.totais = {"enviados": 0, "recebidos": 0, "descartados": 0}
        self._por_id = {p.id: p for p in config.pares}

    # --- TUN -> rede ---------------------------------------------------

    def da_tun(self, pacote: bytes) -> None:
        try:
            cabecalho = ipv4.ler(pacote)
        except ipv4.PacoteInvalido as erro:
            # O Linux manda IPv6 de descoberta em toda interface nova. É ruído.
            if str(erro) != "nao_e_ipv4":
                self._descartar(str(erro), direcao="saida")
            return
        par = self._par_da_rota(cabecalho.destino)
        if par is None:
            self._descartar("sem_par_para_destino", direcao="saida", destino_interno=str(cabecalho.destino))
        elif par.endpoint is None:
            self._descartar("par_sem_endpoint", direcao="saida", par=par.nome)
        else:
            self._enviar(par, DADOS, pacote)

    def _par_da_rota(self, destino: IPv4Address) -> Par | None:
        """Escolhe o par pela rede mais específica, como uma tabela de rotas."""
        candidatos = [(r.prefixlen, p) for p in self.config.pares for r in p.redes if destino in r]
        return max(candidatos, key=lambda c: c[0])[1] if candidatos else None

    def _enviar(self, par: Par, tipo: int, carga: bytes = b"") -> None:
        mensagem = Mensagem(tipo, self.config.id, self.contador, carga)
        self.contador += 1
        try:
            self.udp.sendto(mensagem.codificar(), par.endpoint)
        except OSError as erro:
            self._descartar("falha_no_envio", par=par.nome, erro=str(erro))
        else:
            self.totais["enviados"] += 1

    # --- rede -> TUN ---------------------------------------------------

    def da_rede(self, datagrama: bytes, origem: tuple[str, int]) -> None:
        externo = {"srcip": origem[0], "srcport": origem[1]}
        try:
            mensagem = protocolo.decodificar(datagrama)
        except protocolo.MensagemInvalida as erro:
            return self._descartar(str(erro), **externo)

        # ETAPA 1: o id é só um número que qualquer um pode escrever.
        # Isto identifica, mas não autentica.
        par = self._por_id.get(mensagem.emissor)
        if par is None:
            return self._descartar("par_desconhecido", id=mensagem.emissor, **externo)

        if mensagem.tipo == DADOS:
            try:
                cabecalho = ipv4.ler(mensagem.carga)
            except ipv4.PacoteInvalido as erro:
                return self._descartar(str(erro), par=par.nome, **externo)
            # Um par só pode usar IPs internos que são dele.
            if not any(cabecalho.origem in rede for rede in par.redes):
                return self._descartar("origem_interna_nao_permitida", par=par.nome,
                                       origem_interna=str(cabecalho.origem), **externo)

        self._atualizar_endpoint(par, origem)
        self.totais["recebidos"] += 1
        if mensagem.tipo == DADOS:
            try:
                self.tun.escrever(mensagem.carga)
            except OSError as erro:
                self._descartar("tun_recusou", par=par.nome, erro=str(erro))

    def _atualizar_endpoint(self, par: Par, origem: tuple[str, int]) -> None:
        """Roaming: o par pode trocar de rede e continuar conectado.

        ETAPA 1: sem autenticação, um atacante também pode "trocar de rede"
        no lugar dele e passar a receber o tráfego.
        """
        if par.endpoint == origem:
            return
        anterior, par.endpoint = par.endpoint, origem
        self.registro.evento(
            "endpoint_mudou" if anterior else "par_conectado",
            par=par.nome, srcip=origem[0], srcport=origem[1],
            **({"endpoint_anterior": f"{anterior[0]}:{anterior[1]}"} if anterior else {}),
        )

    # --- laço principal ------------------------------------------------

    def _descartar(self, motivo: str, **campos) -> None:
        self.totais["descartados"] += 1
        self.registro.descarte(motivo, **campos)

    def enviar_keepalives(self) -> None:
        for par in self.config.pares:
            if par.endpoint:
                self._enviar(par, KEEPALIVE)

    def executar(self) -> None:
        self.udp.setblocking(False)
        seletor = selectors.DefaultSelector()
        seletor.register(self.tun, selectors.EVENT_READ, self._ler_tun)
        seletor.register(self.udp, selectors.EVENT_READ, self._ler_udp)
        proximo_keepalive = time.monotonic()
        while self.rodando:
            if self.config.keepalive and time.monotonic() >= proximo_keepalive:
                self.enviar_keepalives()
                proximo_keepalive = time.monotonic() + self.config.keepalive
            # Dorme até haver algo para ler; acorda a cada 1 s para o keepalive.
            for chave, _ in seletor.select(timeout=1.0):
                chave.data()
        seletor.close()

    def _ler_tun(self) -> None:
        try:
            self.da_tun(self.tun.ler())
        except BlockingIOError:
            pass

    def _ler_udp(self) -> None:
        try:
            datagrama, origem = self.udp.recvfrom(65535)
        except BlockingIOError:
            return
        self.da_rede(datagrama, origem)
