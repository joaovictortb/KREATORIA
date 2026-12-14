"""O que o serviço entrega a um motor para executar uma geração."""

from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from itertools import zip_longest
from pathlib import Path
from typing import Any

from .dominio import Video

PULSO_S = 10.0


@dataclass(frozen=True)
class Trabalho:
    """Uma unidade a gerar: uma imagem, um áudio, um vídeo."""

    alvo: str
    n: int  # número da cena ou do bloco, usado no nome do arquivo
    texto: str = ""
    semente: int = 0  # 0 = a padrão do motor
    entrada: str | None = None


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
    trabalhos: list[Trabalho] = field(default_factory=list)
    # Registra um arquivo assim que fica pronto: aparece na tela na hora e sobrevive se o resto falhar.
    entregar: Callable[[Trabalho, str, dict[str, Any]], None] = lambda _t, _arquivo, _meta: None
    video: Video | None = None  # cópia do momento do pedido
    base: Path | None = None  # pasta dos caminhos relativos de `video`
    formato: str = "v"  # "v" vertical, "h" horizontal

    def lista(self) -> list[Trabalho]:
        if self.trabalhos:
            return self.trabalhos
        pares = zip_longest(self.textos, self.entradas)
        return [Trabalho(alvo=str(i), n=i, texto=t or "", entrada=e) for i, (t, e) in enumerate(pares, 1)]

    def destino(self, trabalho: Trabalho, prefixo: str, extensao: str) -> Path:
        """Caminho livre para a tomada: cena03.png, cena03_v2.png..."""
        nome = f"{prefixo}{trabalho.n:02d}"
        k = 1
        while True:
            caminho = self.pasta_saida / f"{nome}{f'_v{k}' if k > 1 else ''}{extensao}"
            if caminho not in self._usados:
                self._usados.add(caminho)
                return caminho
            k += 1

    _usados: set[Path] = field(default_factory=set, repr=False, compare=False)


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
