"""Uso: python3 -m minivpn --config exemplos/servidor.toml [--log arquivo.json]"""

import argparse
import signal
import socket
import sys

from .config import carregar
from .no import No
from .registro import Registro
from .tun import Tun


def main() -> int:
    leitor = argparse.ArgumentParser(prog="minivpn", description="mini-VPN de estudo. Não use em produção.")
    leitor.add_argument("--config", required=True, help="arquivo TOML")
    leitor.add_argument("--log", help="arquivo JSON de eventos (padrão: tela)")
    argumentos = leitor.parse_args()

    try:
        config = carregar(argumentos.config)
    except (OSError, ValueError) as erro:
        print(f"Erro na configuração: {erro}", file=sys.stderr)
        return 2

    print("AVISO: etapa 1, túnel SEM criptografia e SEM autenticação.", file=sys.stderr)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        udp.bind(config.escuta)
        tun = Tun(config.interface)
    except PermissionError:
        print("Erro: criar a interface TUN exige root.", file=sys.stderr)
        return 1
    except OSError as erro:
        print(f"Erro ao abrir a rede: {erro}", file=sys.stderr)
        return 1

    registro = Registro(config.nome, argumentos.log)
    no = No(config, tun, udp, registro)

    def parar(*_):
        no.rodando = False

    signal.signal(signal.SIGINT, parar)
    signal.signal(signal.SIGTERM, parar)
    try:
        tun.configurar(str(config.endereco), config.mtu, config.rotas())
        registro.evento("tunel_iniciado", interface=config.interface, endereco=str(config.endereco),
                        porta=config.escuta[1], criptografia=False)
        no.executar()
        registro.evento("tunel_encerrado", **no.totais)
    finally:
        tun.fechar()
        udp.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
