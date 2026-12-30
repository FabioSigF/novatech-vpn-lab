import os

import pytest

from minivpn.protocolo import DADOS, KEEPALIVE, TAMANHO_CABECALHO, Mensagem, MensagemInvalida, decodificar


def test_bytes_exatos_do_cabecalho():
    dados = Mensagem(DADOS, emissor=50, contador=7, carga=b"IP").codificar()
    assert TAMANHO_CABECALHO == 16
    assert dados.hex() == "01" "01" "0000" "00000032" "0000000000000007" + b"IP".hex()


def test_ida_e_volta():
    original = Mensagem(DADOS, 50, 2**64 - 1, b"x" * 1420)
    assert decodificar(original.codificar()) == original


@pytest.mark.parametrize("dados, motivo", [
    (b"", "cabecalho_incompleto"),
    (b"\x01" * 15, "cabecalho_incompleto"),
    (b"\x02\x01" + bytes(14) + b"a", "versao_desconhecida"),
    (b"\x01\x01\x00\x01" + bytes(12) + b"a", "reservado_diferente_de_zero"),
    (b"\x01\x09" + bytes(14), "tipo_desconhecido"),
    (b"\x01\x01" + bytes(14), "dados_sem_carga"),
    (Mensagem(KEEPALIVE, 1, 0).codificar() + b"a", "keepalive_com_carga"),
])
def test_mensagens_invalidas(dados, motivo):
    with pytest.raises(MensagemInvalida, match=motivo):
        decodificar(dados)


def test_lixo_aleatorio_nunca_derruba_o_programa():
    for i in range(20000):
        try:
            decodificar(os.urandom(i % 64))
        except MensagemInvalida:
            pass
