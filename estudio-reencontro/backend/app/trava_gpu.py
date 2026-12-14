"""Trava exclusiva da placa de vídeo, compartilhada com o pipeline (`estudio.gpu`).

Protocolo: bloqueio do 1º byte de `gpu.lock`; quem segura se identifica em `gpu.lock.json`.
O sistema operacional solta o bloqueio se o processo morrer.
"""

from __future__ import annotations

import contextlib
import json
import os
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import IO

if os.name == "nt":
    import msvcrt

    def _bloquear(arquivo: IO[str]) -> None:
        arquivo.seek(0)
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)

    def _soltar(arquivo: IO[str]) -> None:
        arquivo.seek(0)
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _bloquear(arquivo: IO[str]) -> None:
        fcntl.flock(arquivo, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _soltar(arquivo: IO[str]) -> None:
        fcntl.flock(arquivo, fcntl.LOCK_UN)


class TravaGpu:
    def __init__(self, caminho: Path, espera_s: float = 2.0) -> None:
        self._caminho = caminho
        self._info = caminho.with_name(caminho.name + ".json")
        self._espera_s = espera_s

    @contextlib.contextmanager
    def segurar(self, dono: str, cancelado: Callable[[], bool] = lambda: False) -> Iterator[bool]:
        """Espera a vez e segura a placa. Entrega False, sem a trava, se for cancelado durante a espera."""
        self._caminho.parent.mkdir(parents=True, exist_ok=True)
        with open(self._caminho, "a+", encoding="utf-8") as arquivo:
            while True:
                try:
                    _bloquear(arquivo)
                    break
                except OSError:
                    if cancelado():
                        yield False
                        return
                    time.sleep(self._espera_s)
            try:
                self._info.write_text(
                    json.dumps({"dono": dono, "pid": os.getpid(), "desde": time.time()}), encoding="utf-8"
                )
                yield True
            finally:
                with contextlib.suppress(OSError):
                    self._info.unlink()
                _soltar(arquivo)

    def dono(self) -> str | None:
        """Quem está com a placa agora, ou None se ela está livre."""
        try:
            with open(self._caminho, "a+", encoding="utf-8") as arquivo:
                try:
                    _bloquear(arquivo)
                except OSError:
                    try:
                        return str(json.loads(self._info.read_text(encoding="utf-8")).get("dono") or "desconhecido")
                    except (OSError, ValueError):
                        return "desconhecido"
                _soltar(arquivo)
        except OSError:  # pasta da trava ainda não existe: ninguém a segura
            pass
        return None
