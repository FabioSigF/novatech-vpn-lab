"""Interface TUN: uma placa de rede cujo "cabo" é este programa.

Quando o kernel roteia um pacote para a TUN, ele aparece no read(). Quando
fazemos write(), o kernel trata os bytes como um pacote recebido da rede.

TUN trabalha com pacotes IP (camada 3). TAP trabalharia com quadros Ethernet.
"""

import fcntl
import os
import struct
import subprocess

# Constantes de <linux/if_tun.h>
TUNSETIFF = 0x400454CA
IFF_TUN = 0x0001
IFF_NO_PI = 0x1000    # sem os 4 bytes extras que o kernel colocaria antes do pacote

TAMANHO_LEITURA = 65535


class Tun:
    def __init__(self, nome: str):
        if len(nome.encode()) > 15:
            raise ValueError("o nome da interface tem no máximo 15 caracteres")
        self.nome = nome
        self.fd = os.open("/dev/net/tun", os.O_RDWR | os.O_NONBLOCK)
        try:
            # struct ifreq: 16 bytes de nome, 2 de opções e o resto zerado
            fcntl.ioctl(self.fd, TUNSETIFF, struct.pack("16sH22x", nome.encode(), IFF_TUN | IFF_NO_PI))
        except OSError:
            os.close(self.fd)
            raise

    def configurar(self, endereco: str, mtu: int, rotas) -> None:
        """Usa o comando `ip` para que cada passo possa ser repetido à mão."""
        self._ip("address", "add", endereco, "dev", self.nome)
        self._ip("link", "set", "dev", self.nome, "mtu", str(mtu), "up")
        for rota in rotas:
            self._ip("route", "add", str(rota), "dev", self.nome)

    @staticmethod
    def _ip(*argumentos: str) -> None:
        subprocess.run(["ip", *argumentos], check=True)

    def fileno(self) -> int:
        return self.fd

    def ler(self) -> bytes:
        return os.read(self.fd, TAMANHO_LEITURA)

    def escrever(self, pacote: bytes) -> None:
        os.write(self.fd, pacote)

    def fechar(self) -> None:
        os.close(self.fd)    # a interface some junto com o descritor
