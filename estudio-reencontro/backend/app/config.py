"""Caminhos e serviços externos. Tudo pode ser trocado por variável de ambiente (ver README)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MONOREPO = RAIZ.parent


def _ligado(valor: str | None) -> bool:
    return (valor or "").strip().lower() in {"1", "true", "sim", "on"}


def _trava_padrao() -> Path:
    """Mesmo arquivo usado por `estudio.gpu`. Numa máquina sem D:/caches, a trava vale só para o painel."""
    pasta = Path("D:/caches")
    return pasta / "gpu.lock" if pasta.is_dir() else RAIZ / "dados" / "gpu.lock"


DEMO = _ligado(os.environ.get("ESTUDIO_DEMO"))
# A demonstração usa outra pasta: arquivos falsos nunca se misturam com a produção.
DADOS = Path(os.environ.get("ESTUDIO_DADOS") or RAIZ / ("dados-demo" if DEMO else "dados") / "estudio.db")
PASTA_PIPELINE = Path(os.environ.get("ESTUDIO_PIPELINE") or MONOREPO / "studio-1445b283" / "reencontro")
PYTHON_PIPELINE = os.environ.get("ESTUDIO_PYTHON_PIPELINE") or sys.executable
VOICE_STUDIO_URL = os.environ.get("ESTUDIO_VOICE_STUDIO_URL") or "http://127.0.0.1:3900"
TRAVA_GPU = Path(os.environ.get("ESTUDIO_TRAVA_GPU") or _trava_padrao())
# Trilha de fundo da montagem (a mesma das séries do pipeline).
MUSICA = Path(
    os.environ.get("ESTUDIO_MUSICA")
    or MONOREPO / "shared" / "frameforge-projects" / "jose-egito" / "musica" / "Sad_Trio.mp3"
)
# Montagens, legendas e capas ao mesmo tempo. Não usam a placa, então rodam junto com imagens e voz.
PROCESSADOR_SIMULTANEAS = int(os.environ.get("ESTUDIO_SIMULTANEAS") or 2)
MODELO_WHISPER = Path(
    os.environ.get("ESTUDIO_MODELO_WHISPER")
    or MONOREPO
    / "shared"
    / "whisper"
    / "models--Systran--faster-whisper-base"
    / "snapshots"
    / "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
)
