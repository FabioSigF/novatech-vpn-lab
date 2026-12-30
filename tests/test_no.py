import json
import struct
from ipaddress import IPv4Address

import pytest

from minivpn import ipv4
from minivpn.config import ConfigInvalida, interpretar
from minivpn.no import No
from minivpn.protocolo import DADOS, KEEPALIVE, Mensagem, decodificar
from minivpn.registro import Registro

CASA = ("192.168.56.50", 40000)


def pacote(origem, destino, dados=b"oi"):
    return struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(dados), 0, 0, 64, 17, 0,
                       IPv4Address(origem).packed, IPv4Address(destino).packed) + dados


class TunFalsa:
    def __init__(self):
        self.escritos = []

    def escrever(self, p):
        self.escritos.append(p)


class UdpFalso:
    def __init__(self):
        self.enviados = []

    def sendto(self, dados, destino):
        self.enviados.append((dados, destino))


class RegistroFalso:
    def __init__(self):
        self.eventos = []

    def evento(self, evento, **campos):
        self.eventos.append((evento, campos))

    def descarte(self, motivo, **campos):
        self.eventos.append((motivo, campos))

    def nomes(self):
        return [e for e, _ in self.eventos]


def dados_servidor():
    return {
        "local": {"nome": "gw", "id": 1, "endereco": "10.50.50.1/24", "escuta": "0.0.0.0:51820"},
        "par": [{"nome": "a", "id": 50, "redes": ["10.50.50.50/32"]},
                {"nome": "b", "id": 51, "redes": ["10.50.50.51/32"]}],
    }


@pytest.fixture
def no():
    return No(interpretar(dados_servidor()), TunFalsa(), UdpFalso(), RegistroFalso())


def test_entrega_na_tun_e_aprende_o_endpoint(no):
    p = pacote("10.50.50.50", "10.10.10.30")
    no.da_rede(Mensagem(DADOS, 50, 0, p).codificar(), CASA)
    assert no.tun.escritos == [p]
    assert no.config.pares[0].endpoint == CASA
    assert no.registro.nomes() == ["par_conectado"]


def test_resposta_vai_para_o_par_certo(no):
    no.da_rede(Mensagem(KEEPALIVE, 50, 0).codificar(), CASA)
    no.da_rede(Mensagem(KEEPALIVE, 51, 0).codificar(), ("192.168.56.20", 5000))
    p = pacote("10.10.10.30", "10.50.50.51")
    no.da_tun(p)
    (dados, destino), = no.udp.enviados
    assert destino == ("192.168.56.20", 5000)
    assert decodificar(dados) == Mensagem(DADOS, 1, 0, p)


def test_contador_cresce(no):
    no.da_rede(Mensagem(KEEPALIVE, 50, 0).codificar(), CASA)
    for _ in range(3):
        no.da_tun(pacote("10.10.10.30", "10.50.50.50"))
    assert [decodificar(d).contador for d, _ in no.udp.enviados] == [0, 1, 2]


def test_par_nao_usa_ip_interno_de_outro(no):
    no.da_rede(Mensagem(DADOS, 50, 0, pacote("10.50.50.51", "10.10.10.30")).codificar(), CASA)
    assert no.tun.escritos == []
    assert no.config.pares[0].endpoint is None     # pacote ruim não muda o endpoint
    assert no.registro.nomes() == ["origem_interna_nao_permitida"]


def test_par_desconhecido(no):
    no.da_rede(Mensagem(KEEPALIVE, 99, 0).codificar(), CASA)
    assert no.registro.nomes() == ["par_desconhecido"]


def test_sem_endpoint_ou_sem_rota_descarta(no):
    no.da_tun(pacote("10.10.10.30", "10.50.50.50"))
    no.da_tun(pacote("10.10.10.30", "8.8.8.8"))
    assert no.udp.enviados == []
    assert no.registro.nomes() == ["par_sem_endpoint", "sem_par_para_destino"]


# As duas falhas propositais da etapa 1. Estes testes vão MUDAR nas etapas 2 e 3.

def test_FALHA_etapa1_replay_e_aceito(no):
    capturado = Mensagem(DADOS, 50, 0, pacote("10.50.50.50", "10.10.10.30")).codificar()
    no.da_rede(capturado, CASA)
    no.da_rede(capturado, CASA)
    assert len(no.tun.escritos) == 2


def test_FALHA_etapa1_atacante_sequestra_o_endpoint(no):
    no.da_rede(Mensagem(KEEPALIVE, 50, 0).codificar(), CASA)
    no.da_rede(Mensagem(KEEPALIVE, 50, 0).codificar(), ("192.168.56.66", 6666))
    no.da_tun(pacote("10.10.10.30", "10.50.50.50"))
    assert no.udp.enviados[0][1] == ("192.168.56.66", 6666)
    assert no.registro.nomes() == ["par_conectado", "endpoint_mudou"]


@pytest.mark.parametrize("dados, motivo", [
    (b"", "pacote_vazio"),
    (b"\x60" + bytes(39), "nao_e_ipv4"),
    (b"\x45" + bytes(10), "cabecalho_ip_invalido"),
    (b"\x41" + bytes(30), "cabecalho_ip_invalido"),
    (pacote("1.1.1.1", "2.2.2.2") + b"sobra", "tamanho_ip_divergente"),
])
def test_ipv4_invalido(dados, motivo):
    with pytest.raises(ipv4.PacoteInvalido, match=motivo):
        ipv4.ler(dados)


def test_config_recusa_id_repetido_e_campo_ausente():
    dados = dados_servidor()
    dados["par"][1]["id"] = 50
    with pytest.raises(ConfigInvalida, match="repetidos"):
        interpretar(dados)
    dados = dados_servidor()
    del dados["local"]["endereco"]
    with pytest.raises(ConfigInvalida, match="endereco"):
        interpretar(dados)


def test_log_limita_repeticao(tmp_path):
    agora = [0.0]
    registro = Registro("gw", str(tmp_path / "log.json"), intervalo=10, relogio=lambda: agora[0])
    for _ in range(1000):
        registro.descarte("par_desconhecido", srcip="1.2.3.4")
    agora[0] = 11
    registro.descarte("par_desconhecido", srcip="1.2.3.4")
    linhas = [json.loads(l) for l in (tmp_path / "log.json").read_text().splitlines()]
    assert [l["suprimidos"] for l in linhas] == [0, 999]
    assert linhas[0]["evento"] == "pacote_descartado"
