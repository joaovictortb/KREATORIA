"""O que o serviço entrega a um motor para executar uma geração."""

from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

PULSO_S = 10.0


@dataclass(frozen=True)
class ContextoGeracao:
    textos: list[str]
    narrador_id: str | None
    pasta_saida: Path
    progresso: Callable[[float], None]
    concluir: Callable[[str | None, list[str]], None]
    cancelado: Callable[[], bool]
    entradas: list[str] = field(default_factory=list)  # arquivos de entrada (ex.: WAVs para legendar)
    sinal: Callable[[], None] = lambda: None  # "ainda estou trabalhando", sem mudar o progresso


@contextlib.contextmanager
def pulsando(contexto: ContextoGeracao, intervalo_s: float = PULSO_S) -> Iterator[None]:
    """Envia sinal de vida enquanto o motor trabalha ou espera a placa.

    Um bloco de voz leva até ~350 s: sem isso a etapa parecia travada no meio do trabalho.
    Um motor preso de verdade termina pelo próprio tempo limite, que vira erro da geração.
    """
    parar = threading.Event()

    def pulsar() -> None:
        while not parar.wait(intervalo_s):
            contexto.sinal()

    thread = threading.Thread(target=pulsar, daemon=True, name="pulso")
    thread.start()
    try:
        yield
    finally:
        parar.set()
        thread.join()
