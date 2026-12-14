"""Acesso aos módulos leves do pipeline (`estudio.*`) de dentro do backend.

Só para o que roda rápido e sem placa (alinhar, revisao_voz, serie). Trabalho pesado vai em
subprocesso, com o Python do pipeline (ver processo.py e a pasta pontes/).
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from .config import PASTA_PIPELINE

PONTES = Path(__file__).resolve().parents[1] / "pontes"
PASTA_VOZES = PASTA_PIPELINE / "vozes"


def modulo(nome: str) -> ModuleType:
    if not (PASTA_PIPELINE / "estudio").is_dir():
        raise RuntimeError(f"Pipeline não encontrado em {PASTA_PIPELINE} (defina ESTUDIO_PIPELINE)")
    if str(PASTA_PIPELINE) not in sys.path:
        sys.path.append(str(PASTA_PIPELINE))
    return importlib.import_module(f"estudio.{nome}")


def narradores() -> list[dict[str, Any]]:
    """Vozes do pipeline. O id é o caminho relativo a vozes/, o mesmo usado em serie.json."""
    saida = []
    for arquivo in [*sorted(PASTA_VOZES.glob("narradores/*.json")), *sorted(PASTA_VOZES.glob("voz_*.json"))]:
        try:
            cfg = json.loads(arquivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if "engine" not in cfg:
            continue
        ref = cfg.get("ref_audio")
        saida.append(
            {
                "id": arquivo.relative_to(PASTA_VOZES).as_posix(),
                "nome": arquivo.stem.removeprefix("voz_").replace("_", " ").replace("-", " ").capitalize(),
                "disponivel": not ref or (PASTA_VOZES / ref).is_file(),
            }
        )
    return saida


def revisar_voz(wav: Path, texto: str) -> dict[str, Any] | None:
    """Mede a fala com `estudio.revisao_voz` (só sinal, sem Whisper). None = não medido."""
    from .motor_legenda import ler_wav_16k_mono

    try:
        rv = modulo("revisao_voz")
        amostras = ler_wav_16k_mono(str(wav))
        pontas = rv.medir_pontas(amostras)
        fala: dict[str, Any] = {
            "pontas": pontas,
            "entonacao": rv.medir_entonacao(rv.contorno_f0(amostras)),
            "emocao": rv.emocao_esperada(texto),
        }
        if pontas.get("segundos_fala"):
            fala["ritmo"] = round(len(texto.split()) / pontas["segundos_fala"], 2)
        graves, avisos = rv.avaliar(fala, {})
        return {"graves": graves, "avisos": avisos, "duracao": pontas["duracao"]}
    except Exception:  # noqa: BLE001 - medir é um extra: nunca derruba uma narração pronta
        return None
