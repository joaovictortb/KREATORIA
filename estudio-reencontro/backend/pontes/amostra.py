"""Roda com o Python do pipeline: três quadros de um visual, feitos pelo render de verdade.

Uso: python amostra.py <pasta com visual.json> <imagem ou vazio>
Saída: 1.jpg (gancho), 2.jpg (título do bloco) e 3.jpg (placa final) na mesma pasta.
"""

import json
import math
import struct
import subprocess
import sys
import wave
from pathlib import Path

from estudio import render_jose as rj
from estudio.serie import Serie
from PIL import Image

import visual

TAXA = 16000
LARGURA, ALTURA = 1080, 1920
BLOCOS = (("E Jonas fugiu", ""), ("Deus o chamou", "A fuga de Jonas"))

pasta, imagem = Path(sys.argv[1]), sys.argv[2]


def gravar(nome: str, dados) -> None:
    (pasta / nome).write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


def tom(arquivo: Path, segundos: float) -> None:
    """O render mede volume de verdade: silêncio total não serve."""
    with wave.open(str(arquivo), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        total = int(TAXA * segundos)
        w.writeframes(b"".join(struct.pack("<h", int(2000 * math.sin(i / 12))) for i in range(total)))


visual.aplicar(rj, json.loads((pasta / "visual.json").read_text(encoding="utf-8")))
rj.FPS, rj.CAUDA, rj.XF = 4, 1.5, 0.3  # poucos quadros: só três são aproveitados

saida = pasta / "p1"
for sub in (pasta / "roteiro", saida / "img"):
    sub.mkdir(parents=True)
origem = Image.open(imagem).convert("RGB") if imagem else Image.linear_gradient("L").resize((832, 1216)).convert("RGB")
tempos = []
for b, (texto, titulo) in enumerate(BLOCOS, 1):
    origem.save(saida / "img" / f"cena{b:02d}_v.png")
    audio = pasta / f"{b}.wav"
    tom(audio, 2.0)
    palavras = [{"w": w, "t": i * 0.4, "d": 0.4} for i, w in enumerate(texto.split())]
    tempos.append(
        {"b": b, "cenas": [b], "frases": [texto], "texto": texto, "titulo": titulo, "ref": "Jonas 1:3"}
        | {"wav": str(audio), "palavras": palavras}
    )
tom(pasta / "musica.wav", 3.0)
gravar("serie.json", {"slug": "amostra", "titulo": "Jonas", "livro": "Jonas", "abrev": "Jn", "total": 1, "voz": ""}
       | {"musica": str(pasta / "musica.wav"), "credito_musica": "", "formato": "jose", "camera": "pan"})
gravar("cenas_p1.json", {"cenas": {"1": {}, "2": {}}, "gancho": "E se você pudesse FUGIR?", "comenta": "AMÉM"}
       | {"final": ["Manda para quem precisa ouvir isso hoje.", "Jonas"]})
(pasta / "roteiro" / "parte1.md").write_text(
    "".join(f"| {b} | {t} | Jn 1:3 | - | - |\n" for b, (t, _) in enumerate(BLOCOS, 1)), encoding="utf-8"
)
gravar("p1/tempos_blocos.json", tempos)

video = pasta / "amostra.mp4"
fim = rj.renderizar(Serie.abrir(str(pasta)), 1, LARGURA, ALTURA, str(video))
segundo_bloco = rj.INICIO + 2.0 + rj.GAP_PADRAO
for n, instante in enumerate((1.2, segundo_bloco + 1.0, fim - 0.5), 1):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-ss", f"{instante:.2f}", "-i", str(video), "-frames:v", "1"]
        + ["-vf", "scale=540:-2", "-q:v", "3", str(pasta / f"{n}.jpg")],
        check=True,
    )
