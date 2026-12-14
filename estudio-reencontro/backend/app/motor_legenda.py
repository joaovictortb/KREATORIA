"""Motor de legendas: transcreve cada WAV de narração com faster-whisper e grava SRT + JSON.

Roda em CPU (int8) de propósito: não disputa VRAM com o VoxCPM2 nem com o Flux.
O modelo é carregado sob demanda e reaproveitado entre gerações.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from .motor_voz import ContextoGeracao

MODELO_PADRAO = (
    Path(__file__).resolve().parents[2].parent
    / "shared"
    / "whisper"
    / "models--Systran--faster-whisper-base"
    / "snapshots"
    / "ebe41f70d5b6dfa9166e2c581c45c9c0cfc57b66"
)
IDIOMA = "pt"


class Transcritor(Protocol):
    def transcrever(self, caminho: str) -> list[dict[str, Any]]:
        """Devolve segmentos: [{"inicio": float, "fim": float, "texto": str}, ...]."""
        ...


class FasterWhisperTranscritor:
    def __init__(self, caminho_modelo: Path = MODELO_PADRAO) -> None:
        self._caminho = caminho_modelo
        self._modelo = None

    def _carregar(self):  # type: ignore[no-untyped-def]
        if self._modelo is None:
            from faster_whisper import (
                WhisperModel,  # import tardio: o módulo carrega sem a lib
            )

            self._modelo = WhisperModel(str(self._caminho), device="cpu", compute_type="int8")
        return self._modelo

    def transcrever(self, caminho: str) -> list[dict[str, Any]]:
        # Áudio lido aqui (wave + numpy) em vez de pelo PyAV, que é incompatível com o faster-whisper atual.
        segmentos, _info = self._carregar().transcribe(ler_wav_16k_mono(caminho), language=IDIOMA, vad_filter=True)
        return [{"inicio": s.start, "fim": s.end, "texto": s.text.strip()} for s in segmentos]


TAXA_WHISPER = 16000


def ler_wav_16k_mono(caminho: str):  # type: ignore[no-untyped-def]
    """Lê um WAV PCM 16 bits e devolve float32 mono em 16 kHz, que é o que o Whisper espera."""
    import wave

    import numpy as np

    with wave.open(caminho, "rb") as w:
        if w.getsampwidth() != 2:
            raise ValueError(f"WAV com {w.getsampwidth() * 8} bits não suportado (esperado 16)")
        canais, taxa = w.getnchannels(), w.getframerate()
        bruto = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    if canais > 1:
        bruto = bruto.reshape(-1, canais).mean(axis=1)
    if taxa == TAXA_WHISPER:
        return bruto
    if taxa % TAXA_WHISPER == 0:  # razão inteira (ex.: 48 kHz → 16 kHz): média de grupos, filtro simples
        fator = taxa // TAXA_WHISPER
        tamanho = (len(bruto) // fator) * fator
        return bruto[:tamanho].reshape(-1, fator).mean(axis=1)
    destino = np.linspace(0, len(bruto) - 1, int(len(bruto) * TAXA_WHISPER / taxa))
    return np.interp(destino, np.arange(len(bruto)), bruto).astype(np.float32)


def formatar_tempo_srt(segundos: float) -> str:
    """Formato SRT: HH:MM:SS,mmm."""
    total_ms = max(0, round(segundos * 1000))
    horas, resto = divmod(total_ms, 3_600_000)
    minutos, resto = divmod(resto, 60_000)
    seg, ms = divmod(resto, 1000)
    return f"{horas:02d}:{minutos:02d}:{seg:02d},{ms:03d}"


def gerar_srt(segmentos: list[dict[str, Any]]) -> str:
    blocos = []
    for s in segmentos:
        texto = s["texto"].strip()
        if not texto:
            continue
        numero = len(blocos) + 1  # numeração contínua, sem buracos por segmentos vazios
        blocos.append(f"{numero}\n{formatar_tempo_srt(s['inicio'])} --> {formatar_tempo_srt(s['fim'])}\n{texto}\n")
    return "\n".join(blocos)


class MotorWhisper:
    nome = "whisper"

    def __init__(self, transcritor_fabrica: Callable[[], Transcritor] | None = None) -> None:
        self._fabrica = transcritor_fabrica or FasterWhisperTranscritor
        self._transcritor: Transcritor | None = None
        self._trava = threading.Lock()

    def _obter(self) -> Transcritor:
        with self._trava:
            if self._transcritor is None:
                self._transcritor = self._fabrica()
            return self._transcritor

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name="legendas-whisper").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        arquivos: list[str] = []
        total = len(contexto.entradas)
        try:
            if total == 0:
                raise ValueError("Nenhum áudio de entrada para legendar")
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            transcritor = self._obter()
            for indice, wav in enumerate(contexto.entradas, start=1):
                if contexto.cancelado():
                    return
                contexto.progresso(100.0 * (indice - 1) / total)
                segmentos = transcritor.transcrever(wav)
                base = contexto.pasta_saida / f"bloco{indice:02d}"
                base.with_suffix(".srt").write_text(gerar_srt(segmentos), encoding="utf-8")
                base.with_suffix(".json").write_text(
                    json.dumps(segmentos, ensure_ascii=False, indent=2), encoding="utf-8"
                )
                arquivos.append(str(base.with_suffix(".srt")))
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - falha vira erro da geração, nunca derruba o processo
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)
