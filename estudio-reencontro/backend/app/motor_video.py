"""Motores de vídeo: animação (LTX, usa a placa), montagem (render do pipeline, só CPU) e capa (ffmpeg)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from .config import PYTHON_PIPELINE
from .contexto import ContextoGeracao, pulsando
from .montagem import ErroMontagem, escrever_pasta, planejar
from .pipeline import PONTES
from .processo import rodar
from .trava_gpu import TravaGpu

TAMANHO = {"9:16": (1080, 1920), "16:9": (1920, 1080)}
POSICOES_CAPA = (0.0, 0.25, 0.5, 0.75)  # fração do vídeo; a 1ª é o quadro de abertura, onde fica o gancho


class _MotorEmThread:
    nome = ""

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name=self.nome).start()

    def executar(self, contexto: ContextoGeracao) -> None:
        arquivos: list[str] = []
        try:
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            with pulsando(contexto):
                if not self._trabalhar(contexto, arquivos):
                    return  # cancelada: o serviço já registrou
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - falha vira erro da geração, nunca derruba o processo
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)

    def _trabalhar(self, contexto: ContextoGeracao, arquivos: list[str]) -> bool:
        raise NotImplementedError


class MotorClipe(_MotorEmThread):
    """Anima a imagem escolhida de cada cena com `estudio.clipe_item`."""

    nome = "ltx"

    def __init__(
        self,
        trava: TravaGpu | None = None,
        liberar_memoria: Callable[[], None] = lambda: None,
        comando: list[str] | None = None,
    ) -> None:
        self._trava = trava
        self._liberar_memoria = liberar_memoria
        self._comando = comando or [PYTHON_PIPELINE, "-m", "estudio.clipe_item"]

    def _trabalhar(self, contexto: ContextoGeracao, arquivos: list[str]) -> bool:
        self._liberar_memoria()
        trabalhos = contexto.lista()
        for i, t in enumerate(trabalhos):
            contexto.progresso(100.0 * i / len(trabalhos))
            destino = contexto.destino(t, "cena", ".mp4")
            comando = [*self._comando, str(destino), "--imagem", t.entrada or "", f"--movimento={t.texto}"]
            comando += ["--seed", str(t.semente), "--formato", contexto.formato]
            if not rodar(comando, contexto, esperando_placa=self._esperando):
                return False
            arquivos.append(str(destino))
            contexto.entregar(t, str(destino), {})
        return True

    def _esperando(self) -> bool:
        dono = self._trava.dono() if self._trava else None
        return dono is not None and not dono.startswith("clipe-item")


class MotorMontagem(_MotorEmThread):
    nome = "ffmpeg"

    def __init__(self, comando: list[str] | None = None) -> None:
        self._comando = comando or [PYTHON_PIPELINE, str(PONTES / "montar.py")]

    def _trabalhar(self, contexto: ContextoGeracao, arquivos: list[str]) -> bool:
        assert contexto.video is not None and contexto.base is not None
        video = contexto.video
        obra = contexto.pasta_saida / "obra"
        trabalhos = contexto.lista()
        try:
            escrever_pasta(planejar(video, contexto.base), obra, video.parte)
            for i, t in enumerate(trabalhos):
                largura, altura = TAMANHO[t.alvo]
                destino = contexto.destino(t, "video", ".mp4")
                meta: dict[str, Any] = {"formato": t.alvo}

                def ao_ler(linha: str, i: int = i, meta: dict[str, Any] = meta) -> None:
                    if achado := re.match(r"quadro (\d+) de (\d+)", linha):
                        contexto.progresso(100.0 * (i + int(achado[1]) / int(achado[2])) / len(trabalhos))
                    elif linha.startswith("RESULTADO "):
                        meta.update(json.loads(linha.removeprefix("RESULTADO ")))

                contexto.progresso(100.0 * i / len(trabalhos))
                comando = [*self._comando, str(obra), str(video.parte), str(largura), str(altura), str(destino)]
                if not rodar(comando, contexto, ao_ler):
                    return False
                arquivos.append(str(destino))
                contexto.entregar(t, str(destino), meta)
            return True
        finally:
            shutil.rmtree(obra, ignore_errors=True)


class MotorCapa(_MotorEmThread):
    """Tira quadros do vídeo montado. Roda em segundos e não usa a placa."""

    nome = "capa"

    def _trabalhar(self, contexto: ContextoGeracao, arquivos: list[str]) -> bool:
        trabalho = contexto.lista()[0]
        entrada = trabalho.entrada or ""
        duracao = _duracao(entrada)
        for i, posicao in enumerate(reversed(POSICOES_CAPA)):  # a abertura sai por último e vira a escolhida
            if contexto.cancelado():
                return False
            destino = contexto.destino(trabalho, "capa", ".png")
            _ffmpeg(["-ss", f"{duracao * posicao:.2f}", "-i", entrada, "-frames:v", "1", str(destino)])
            arquivos.append(str(destino))
            contexto.entregar(trabalho, str(destino), {"segundo": round(duracao * posicao, 1)})
            contexto.progresso(100.0 * (i + 1) / len(POSICOES_CAPA))
        return True


def _duracao(arquivo: str) -> float:
    comando = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", arquivo]
    r = subprocess.run(comando, capture_output=True, text=True, timeout=60, check=False)
    try:
        return float(r.stdout)
    except ValueError:
        raise ErroMontagem(f"Não consegui ler o vídeo montado: {Path(arquivo).name}") from None


def _ffmpeg(argumentos: list[str]) -> None:
    comando = ["ffmpeg", "-y", "-v", "error", *argumentos]
    r = subprocess.run(comando, capture_output=True, text=True, errors="replace", timeout=120, check=False)
    if r.returncode != 0:
        raise ErroMontagem(r.stderr.strip()[-300:] or "ffmpeg falhou")
