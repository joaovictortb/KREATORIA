"""Barramento de eventos tipados para o SSE (/eventos). Mantém um histórico curto para reconexão."""

from __future__ import annotations

import threading
from collections import deque
from typing import Any


class Barramento:
    def __init__(self, limite: int = 500) -> None:
        self._cond = threading.Condition()
        self._eventos: deque[tuple[int, str, dict[str, Any]]] = deque(maxlen=limite)
        self._ultimo_id = 0

    @property
    def ultimo_id(self) -> int:
        with self._cond:
            return self._ultimo_id

    def publicar(self, tipo: str, dados: dict[str, Any]) -> None:
        with self._cond:
            self._ultimo_id += 1
            self._eventos.append((self._ultimo_id, tipo, dados))
            self._cond.notify_all()

    def desde(self, id_visto: int, espera_s: float) -> list[tuple[int, str, dict[str, Any]]]:
        """Devolve eventos com id > id_visto; espera até `espera_s` se não houver nenhum."""
        with self._cond:
            if self._ultimo_id <= id_visto:
                self._cond.wait(timeout=espera_s)
            return [e for e in self._eventos if e[0] > id_visto]
