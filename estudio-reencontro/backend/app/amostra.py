"""Amostra de um visual: três quadros feitos pelo render de verdade, num vídeo de poucos segundos.

Fica guardada por conteúdo: o mesmo visual com a mesma imagem não é feito de novo.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path

from .config import PASTA_PIPELINE, PYTHON_PIPELINE
from .dominio import Visual
from .pipeline import PONTES

QUADROS = 3
MAX_GUARDADAS = 60
TEMPO_LIMITE_S = 180
CHAVE = re.compile(r"[0-9a-f]{16}")


class ErroAmostra(RuntimeError):
    """A amostra não saiu. A mensagem vai para a tela."""


class Amostras:
    def __init__(self, pasta: Path, comando: list[str] | None = None) -> None:
        self.pasta = pasta
        self._comando = comando or [PYTHON_PIPELINE, str(PONTES / "amostra.py")]
        self._trava = threading.Lock()  # uma de cada vez: a montagem de verdade tem preferência no processador

    def fazer(self, visual: Visual, imagem: Path | None) -> str:
        """Chave da amostra, pronta para ler com `quadro`."""
        # O estilo da pintura só aparece em imagem gerada: não muda nada nestes quadros.
        aparencia = visual.model_dump(exclude={"imagem", "musica_lufs", "fusao"})
        chave = hashlib.sha256(json.dumps([aparencia, str(imagem)], sort_keys=True).encode()).hexdigest()[:16]
        with self._trava:
            destino = self.pasta / chave
            if not destino.is_dir():
                self._render(visual, imagem, destino)
                self._limpar()
            os.utime(destino)
        return chave

    def quadro(self, chave: str, n: int) -> Path | None:
        arquivo = self.pasta / chave / f"{n}.jpg"
        return arquivo if CHAVE.fullmatch(chave) and arquivo.is_file() else None

    def _render(self, visual: Visual, imagem: Path | None, destino: Path) -> None:
        if not PASTA_PIPELINE.is_dir():
            raise ErroAmostra(f"Pipeline não encontrado em {PASTA_PIPELINE} (defina ESTUDIO_PIPELINE)")
        self.pasta.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.pasta) as tmp:
            obra = Path(tmp)
            (obra / "visual.json").write_text(visual.model_dump_json(), encoding="utf-8")
            try:
                r = subprocess.run(
                    [*self._comando, str(obra), str(imagem or "")],
                    cwd=PASTA_PIPELINE,
                    env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(PASTA_PIPELINE)},
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=TEMPO_LIMITE_S,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise ErroAmostra(f"A amostra não saiu: {exc}") from exc
            prontos = [obra / f"{n}.jpg" for n in range(1, QUADROS + 1)]
            if r.returncode != 0 or not all(p.is_file() for p in prontos):
                motivo = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["sem mensagem"]
                raise ErroAmostra(f"A amostra não saiu: {motivo[0][-300:]}")
            parcial = obra / "pronta"
            parcial.mkdir()
            for p in prontos:
                p.replace(parcial / p.name)
            parcial.replace(destino)

    def _limpar(self) -> None:
        guardadas = [p for p in self.pasta.iterdir() if CHAVE.fullmatch(p.name)]
        for velha in sorted(guardadas, key=lambda p: p.stat().st_mtime)[:-MAX_GUARDADAS]:
            shutil.rmtree(velha, ignore_errors=True)
