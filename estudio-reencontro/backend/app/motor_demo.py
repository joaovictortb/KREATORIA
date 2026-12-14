"""Motores de demonstração (ESTUDIO_DEMO=1): arquivos falsos para desenvolver o painel sem GPU.

Nunca entram em uso sozinhos: só com a variável ligada, com aviso na tela e em pasta de dados separada.
"""

from __future__ import annotations

import math
import shutil
import struct
import subprocess
import threading
import time
import wave
import zlib
from collections.abc import Callable
from pathlib import Path

from .contexto import ContextoGeracao
from .motor_legenda import gerar_srt

LARGURA, ALTURA = 416, 608  # metade do tamanho real (832x1216)
TAXA = 16000


def _imagem(destino: Path, indice: int, _texto: str) -> None:
    """PNG em degradê; a cor muda a cada cena."""

    def bloco(tipo: bytes, dados: bytes) -> bytes:
        corpo = tipo + dados
        return struct.pack(">I", len(dados)) + corpo + struct.pack(">I", zlib.crc32(corpo))

    base = [(indice * 67 + 40) % 200, (indice * 101 + 20) % 160, (indice * 43 + 90) % 200]
    linhas = bytearray()
    for y in range(ALTURA):
        fator = 0.35 + 0.65 * y / ALTURA
        linhas += b"\x00" + bytes(int(c * fator) for c in base) * LARGURA
    cabecalho = struct.pack(">IIBBBBB", LARGURA, ALTURA, 8, 2, 0, 0, 0)
    destino.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + bloco(b"IHDR", cabecalho)
        + bloco(b"IDAT", zlib.compress(bytes(linhas)))
        + bloco(b"IEND", b"")
    )


def _voz(destino: Path, indice: int, texto: str) -> None:
    """Tom baixo com a duração aproximada da fala (~2,3 palavras por segundo)."""
    total = int(TAXA * max(1.0, len(texto.split()) / 2.3))
    freq = 180 + 20 * (indice % 5)
    quadros = b"".join(struct.pack("<h", int(2500 * math.sin(2 * math.pi * freq * i / TAXA))) for i in range(total))
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(quadros)


def _legenda(destino: Path, indice: int, entrada: str) -> None:
    with wave.open(entrada, "rb") as w:
        fim = w.getnframes() / w.getframerate()
    texto = f"Legenda de demonstração {indice}"
    destino.write_text(gerar_srt([{"inicio": 0.0, "fim": fim, "texto": texto}]), encoding="utf-8")


def _video(destino: Path, _indice: int, _texto: str) -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg não encontrado no PATH")
    fonte = f"testsrc2=size={LARGURA}x{ALTURA}:rate=30:duration=4"
    comando = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", fonte, "-pix_fmt", "yuv420p", str(destino)]
    subprocess.run(comando, check=True, timeout=60)


RECEITAS: dict[str, tuple[str, Callable[[Path, int, str], None]]] = {
    "flux": ("cena{:02d}.png", _imagem),
    "voxcpm2": ("bloco{:02d}.wav", _voz),
    "whisper": ("bloco{:02d}.srt", _legenda),
    "ffmpeg": ("video{:02d}.mp4", _video),
}


class MotorDemo:
    def __init__(self, nome: str, espera_s: float = 1.5) -> None:
        self.nome = nome
        self._padrao, self._fazer = RECEITAS[nome]
        self._espera_s = espera_s

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name=f"demo-{self.nome}").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        arquivos: list[str] = []
        itens = {"whisper": contexto.entradas, "ffmpeg": ["vídeo"]}.get(self.nome, contexto.textos)
        try:
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            for indice, item in enumerate(itens, start=1):
                if contexto.cancelado():
                    return
                contexto.progresso(100.0 * (indice - 1) / len(itens))
                time.sleep(self._espera_s)
                destino = contexto.pasta_saida / self._padrao.format(indice)
                self._fazer(destino, indice, item)
                arquivos.append(str(destino))
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - falha vira erro da geração, como nos motores reais
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)
