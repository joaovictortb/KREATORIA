"""Motor de legendas: transcreve cada WAV de narração com faster-whisper e grava SRT + JSON.

Roda em CPU (int8) de propósito: não disputa VRAM com o VoxCPM2 nem com o Flux.
O modelo é carregado sob demanda e reaproveitado entre gerações.
"""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from .config import MODELO_WHISPER
from .contexto import ContextoGeracao, Trabalho, pulsando
from .montagem import arquivo_palavras
from .pipeline import modulo

MODELO_PADRAO = MODELO_WHISPER
IDIOMA = "pt"


class Transcritor(Protocol):
    def transcrever(self, caminho: str) -> list[dict[str, Any]]:
        """Devolve segmentos: [{"inicio": float, "fim": float, "texto": str, "palavras": [(palavra, ini, fim)]}].

        `palavras` é opcional; sem ela não há tempo por palavra, que a montagem exige.
        """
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
        segmentos, _info = self._carregar().transcribe(
            ler_wav_16k_mono(caminho), language=IDIOMA, vad_filter=False, word_timestamps=True
        )
        return [
            {
                "inicio": s.start,
                "fim": s.end,
                "texto": s.text.strip(),
                "palavras": [(w.word.strip(), w.start, w.end) for w in (s.words or [])],
            }
            for s in segmentos
        ]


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


def agrupar_palavras(palavras: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Trechos de até 3 palavras, os mesmos que o render mostra na tela."""
    segmentos: list[dict[str, Any]] = []
    atual: list[dict[str, Any]] = []
    for i, p in enumerate(palavras):
        atual.append(p)
        fim_de_frase = re.search(r"[.!?]$", p["w"]) or (re.search(r"[,;:]$", p["w"]) and len(atual) >= 2)
        if len(atual) >= 3 or fim_de_frase or i == len(palavras) - 1:
            ultima = atual[-1]
            texto = " ".join(x["w"] for x in atual)
            segmentos.append({"inicio": atual[0]["t"], "fim": ultima["t"] + ultima["d"], "texto": texto})
            atual = []
    return segmentos


def gravar_legenda(base: Path, palavras: list[dict[str, Any]]) -> Path:
    """Grava o SRT e, ao lado, o tempo de cada palavra para a montagem."""
    srt = base.with_suffix(".srt")
    srt.write_text(gerar_srt(agrupar_palavras(palavras)), encoding="utf-8")
    arquivo_palavras(srt).write_text(json.dumps(palavras, ensure_ascii=False), encoding="utf-8")
    return srt


def _duracao_wav(caminho: str) -> float:
    import wave

    with wave.open(caminho, "rb") as w:
        return w.getnframes() / w.getframerate()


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

    def _legendar(self, trabalho: Trabalho, srt: Path) -> dict[str, Any]:
        """O texto mostrado é sempre o do roteiro; o Whisper só diz quando cada palavra é dita."""
        wav = trabalho.entrada or ""
        prontas = arquivo_palavras(Path(wav))
        if prontas.is_file():  # a narração do pipeline já mediu, com os respiros no lugar
            gravar_legenda(srt, json.loads(prontas.read_text(encoding="utf-8")))
            return {}
        segmentos = self._obter().transcrever(wav)
        srt.with_suffix(".json").write_text(json.dumps(segmentos, ensure_ascii=False, indent=2), encoding="utf-8")
        ouvidas = [tuple(p) for s in segmentos for p in s.get("palavras", [])]
        if not ouvidas or not trabalho.texto:
            srt.write_text(gerar_srt(segmentos), encoding="utf-8")
            return {}
        palavras = modulo("alinhar").casar(trabalho.texto.split(), ouvidas, _duracao_wav(wav))
        gravar_legenda(srt, palavras)
        conferencia = modulo("revisao_voz").comparar_texto(trabalho.texto, ouvidas)
        graves = []
        if conferencia["semelhanca"] < 0.8:
            graves.append(f"texto ouvido é diferente do roteiro ({conferencia['semelhanca']:.0%} igual)")
        if not conferencia["ultima_ok"]:
            graves.append(f"a última palavra, “{conferencia['ultima_palavra']}”, não foi ouvida inteira")
        return {"revisao": {"graves": graves, "avisos": []}, "ouvido": conferencia["ouvido"]}

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name="legendas-whisper").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        arquivos: list[str] = []
        trabalhos = contexto.lista()
        total = len(trabalhos)
        try:
            if total == 0:
                raise ValueError("Nenhum áudio de entrada para legendar")
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            with pulsando(contexto):
                for indice, trabalho in enumerate(trabalhos):
                    if contexto.cancelado():
                        return
                    contexto.progresso(100.0 * indice / total)
                    srt = contexto.destino(trabalho, "bloco", ".srt")
                    meta = self._legendar(trabalho, srt)
                    arquivos.append(str(srt))
                    contexto.entregar(trabalho, str(srt), meta)
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - falha vira erro da geração, nunca derruba o processo
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)
