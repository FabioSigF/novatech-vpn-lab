"""Eventos em JSON, um por linha, no formato que o Wazuh lê direto."""

import json
import sys
import time
from datetime import datetime, timezone


class Registro:
    def __init__(self, no: str, arquivo: str | None = None, intervalo: float = 10.0, relogio=time.monotonic):
        self._no = no
        self._saida = open(arquivo, "a", encoding="utf-8", buffering=1) if arquivo else sys.stdout
        self._intervalo = intervalo
        self._relogio = relogio
        self._ultimo: dict[str, float] = {}
        self._suprimidos: dict[str, int] = {}

    def evento(self, evento: str, **campos) -> None:
        linha = {
            "app": "minivpn",
            "hora": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "no": self._no,
            "evento": evento,
            **campos,
        }
        print(json.dumps(linha, ensure_ascii=False), file=self._saida, flush=True)

    def descarte(self, motivo: str, **campos) -> None:
        """No máximo um evento por motivo a cada intervalo.

        Sem isso, um flood de pacotes inválidos também encheria o disco e o
        SIEM. A chave é só o motivo: por IP, o atacante forjaria origens e
        faria o dicionário crescer sem limite.
        """
        agora = self._relogio()
        ultimo = self._ultimo.get(motivo)
        if ultimo is not None and agora - ultimo < self._intervalo:
            self._suprimidos[motivo] = self._suprimidos.get(motivo, 0) + 1
            return
        self._ultimo[motivo] = agora
        self.evento("pacote_descartado", motivo=motivo,
                    suprimidos=self._suprimidos.pop(motivo, 0), **campos)
