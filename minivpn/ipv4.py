"""Leitura mínima do cabeçalho IPv4: só o que o túnel precisa para decidir."""

import struct
from dataclasses import dataclass
from ipaddress import IPv4Address


class PacoteInvalido(ValueError):
    pass


@dataclass(frozen=True)
class CabecalhoIPv4:
    origem: IPv4Address
    destino: IPv4Address
    protocolo: int       # 1 = ICMP, 6 = TCP, 17 = UDP


def ler(pacote: bytes) -> CabecalhoIPv4:
    if not pacote:
        raise PacoteInvalido("pacote_vazio")
    # O primeiro byte junta dois campos de 4 bits: versão e tamanho do cabeçalho.
    versao = pacote[0] >> 4
    if versao != 4:
        raise PacoteInvalido("nao_e_ipv4")
    tamanho_cabecalho = (pacote[0] & 0x0F) * 4   # medido em palavras de 4 bytes
    if tamanho_cabecalho < 20 or len(pacote) < tamanho_cabecalho:
        raise PacoteInvalido("cabecalho_ip_invalido")
    (tamanho_total,) = struct.unpack_from("!H", pacote, 2)
    if tamanho_total != len(pacote):
        raise PacoteInvalido("tamanho_ip_divergente")
    return CabecalhoIPv4(
        origem=IPv4Address(pacote[12:16]),
        destino=IPv4Address(pacote[16:20]),
        protocolo=pacote[9],
    )
