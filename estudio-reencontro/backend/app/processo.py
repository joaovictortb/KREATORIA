"""Roda um comando do pipeline como subprocesso: lê a saída ao vivo, obedece cancelamento e tempo limite."""

from __future__ import annotations

import contextlib
import os
import queue
import subprocess
import threading
from collections import deque
from collections.abc import Callable
from pathlib import Path

from .config import PASTA_PIPELINE
from .contexto import ContextoGeracao


class ErroProcesso(RuntimeError):
    """O comando falhou. Traz o fim da saída dele, que é onde está o motivo."""


def encerrar_arvore(proc: subprocess.Popen[str]) -> None:
    """Encerra o processo e os filhos (ex.: o ffmpeg aberto pelo render)."""
    if proc.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True, check=False)
        else:
            proc.kill()
    with contextlib.suppress(subprocess.TimeoutExpired):
        proc.wait(timeout=30)


def rodar(
    comando: list[str],
    contexto: ContextoGeracao,
    ao_ler: Callable[[str], None] = lambda _linha: None,
    cwd: Path = PASTA_PIPELINE,
    silencio_max_s: float = 1800.0,
    esperando_placa: Callable[[], bool] = lambda: False,
) -> bool:
    """True se terminou bem, False se foi cancelado. O tempo na fila da placa não conta como silêncio."""
    if not cwd.is_dir():
        raise ErroProcesso(f"pasta do pipeline não encontrada: {cwd} (defina ESTUDIO_PIPELINE)")
    proc = subprocess.Popen(
        comando,
        cwd=str(cwd),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(PASTA_PIPELINE)},
    )
    linhas: queue.Queue[str | None] = queue.Queue()

    def ler() -> None:
        assert proc.stdout is not None
        for linha in proc.stdout:
            linhas.put(linha.rstrip())
        linhas.put(None)

    threading.Thread(target=ler, daemon=True, name="saida-processo").start()
    fim: deque[str] = deque(maxlen=8)
    silencio = 0.0
    try:
        while True:
            if contexto.cancelado():
                return False
            try:
                linha = linhas.get(timeout=1.0)
            except queue.Empty:
                silencio = 0.0 if esperando_placa() else silencio + 1.0
                if silencio >= silencio_max_s:
                    raise ErroProcesso(f"Sem resposta há {silencio_max_s / 60:.0f} min; encerrado") from None
                continue
            if linha is None:
                break
            silencio = 0.0
            if linha.strip():
                fim.append(linha)
                ao_ler(linha)
        if proc.wait(timeout=60) != 0:
            raise ErroProcesso(" | ".join(list(fim)[-3:])[-600:] or f"terminou com código {proc.returncode}")
        return True
    finally:
        encerrar_arvore(proc)
