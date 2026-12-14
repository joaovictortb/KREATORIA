"""Motores de demonstração (ESTUDIO_DEMO=1): arquivos falsos para desenvolver o painel sem GPU.

Nunca entram em uso sozinhos: só com a variável ligada, com aviso na tela e em pasta de dados separada.
"""

from __future__ import annotations

import json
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

from .contexto import ContextoGeracao, Trabalho
from .montagem import arquivo_palavras
from .motor_legenda import gravar_legenda
from .pipeline import revisar_voz

LARGURA, ALTURA = 416, 608  # metade do tamanho real (832x1216)
TAXA = 16000


def _imagem(destino: Path, t: Trabalho) -> None:
    """PNG em degradê; a cor muda a cada tomada."""
    indice = t.semente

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


def _voz(destino: Path, t: Trabalho) -> None:
    """Tom baixo com a duração aproximada da fala (~2,3 palavras por segundo)."""
    palavras = t.texto.split()
    passo = max(1.0, len(palavras) / 2.3) / len(palavras)
    total = int(TAXA * passo * len(palavras))
    freq = 180 + 20 * ((t.n + t.semente) % 5)
    tempos = [{"w": w, "t": round(i * passo, 3), "d": round(passo, 3)} for i, w in enumerate(palavras)]
    arquivo_palavras(destino).write_text(json.dumps(tempos, ensure_ascii=False), encoding="utf-8")
    quadros = b"".join(struct.pack("<h", int(2500 * math.sin(2 * math.pi * freq * i / TAXA))) for i in range(total))
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes(quadros)


def _legenda(destino: Path, t: Trabalho) -> None:
    tempos = arquivo_palavras(Path(t.entrada or ""))
    gravar_legenda(destino, json.loads(tempos.read_text(encoding="utf-8")))


def _video(destino: Path, _t: Trabalho) -> None:
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg não encontrado no PATH")
    fonte = f"testsrc2=size={LARGURA}x{ALTURA}:rate=30:duration=4"
    comando = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", fonte, "-pix_fmt", "yuv420p", str(destino)]
    subprocess.run(comando, check=True, timeout=60)


RECEITAS: dict[str, tuple[str, str, Callable[[Path, Trabalho], None]]] = {
    "flux": ("cena", ".png", _imagem),
    "ltx": ("cena", ".mp4", _video),
    "voxcpm2": ("bloco", ".wav", _voz),
    "whisper": ("bloco", ".srt", _legenda),
    "ffmpeg": ("video", ".mp4", _video),
}


class MotorDemo:
    def __init__(self, nome: str, espera_s: float = 1.5) -> None:
        self.nome = nome
        self._prefixo, self._extensao, self._fazer = RECEITAS[nome]
        self._espera_s = espera_s

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name=f"demo-{self.nome}").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        arquivos: list[str] = []
        trabalhos = contexto.lista()
        try:
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            for indice, trabalho in enumerate(trabalhos):
                if contexto.cancelado():
                    return
                contexto.progresso(100.0 * indice / len(trabalhos))
                time.sleep(self._espera_s)
                destino = contexto.destino(trabalho, self._prefixo, self._extensao)
                self._fazer(destino, trabalho)
                arquivos.append(str(destino))
                meta = {"revisao": revisar_voz(destino, trabalho.texto)} if self.nome == "voxcpm2" else {}
                contexto.entregar(trabalho, str(destino), meta)
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - falha vira erro da geração, como nos motores reais
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)
