"""Formato das mensagens que viajam dentro do UDP.

Cabeçalho de 16 bytes, em big-endian (ordem de rede):

     0        1        2                 4                 8               16
    +--------+--------+-----------------+-----------------+----------------+
    | versão |  tipo  |    reservado    |  id do emissor  |    contador    |
    +--------+--------+-----------------+-----------------+----------------+
    | pacote IP original (só no tipo DADOS)                                |

São 16 bytes porque é o tamanho do cabeçalho de dados do WireGuard, o que
facilita a comparação depois. Os campos não são idênticos aos dele.

ETAPA 1: nada aqui é cifrado nem autenticado. O contador já é enviado, mas
quem recebe ainda não o verifica. As duas falhas são propositais.
"""

import struct
from dataclasses import dataclass

VERSAO = 1

DADOS = 1        # carrega um pacote IP
KEEPALIVE = 2    # vazio: mostra ao outro lado em que IP e porta estamos

# ! = big-endian | B = 1 byte | H = 2 bytes | I = 4 bytes | Q = 8 bytes
_CABECALHO = struct.Struct("!BBHIQ")
TAMANHO_CABECALHO = _CABECALHO.size


class MensagemInvalida(ValueError):
    """O texto da exceção é o motivo que vai para o log."""


@dataclass(frozen=True)
class Mensagem:
    tipo: int
    emissor: int
    contador: int
    carga: bytes = b""

    def codificar(self) -> bytes:
        return _CABECALHO.pack(VERSAO, self.tipo, 0, self.emissor, self.contador) + self.carga


def decodificar(datagrama: bytes) -> Mensagem:
    """Transforma bytes da rede em Mensagem. Tudo que chega aqui é hostil."""
    if len(datagrama) < TAMANHO_CABECALHO:
        raise MensagemInvalida("cabecalho_incompleto")
    versao, tipo, reservado, emissor, contador = _CABECALHO.unpack_from(datagrama)
    if versao != VERSAO:
        raise MensagemInvalida("versao_desconhecida")
    if reservado != 0:
        raise MensagemInvalida("reservado_diferente_de_zero")
    carga = datagrama[TAMANHO_CABECALHO:]
    if tipo == DADOS:
        if not carga:
            raise MensagemInvalida("dados_sem_carga")
    elif tipo == KEEPALIVE:
        if carga:
            raise MensagemInvalida("keepalive_com_carga")
    else:
        raise MensagemInvalida("tipo_desconhecido")
    return Mensagem(tipo, emissor, contador, carga)
