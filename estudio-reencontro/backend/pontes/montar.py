"""Roda com o Python do pipeline: monta um formato e confere o resultado.

Uso: python montar.py <pasta da série> <parte> <largura> <altura> <saida.mp4>
Última linha da saída: RESULTADO {"problemas": [...], "duracao": segundos}
"""

import json
import sys
from pathlib import Path

from estudio import render_jose
from estudio.qualidade import conferir_video
from estudio.serie import Serie

import visual

pasta, parte, largura, altura, saida = sys.argv[1:]
w, h = int(largura), int(altura)
arquivo = Path(pasta) / "visual.json"  # só existe quando o vídeo não usa o visual padrão
if arquivo.is_file():
    visual.aplicar(render_jose, json.loads(arquivo.read_text(encoding="utf-8")))
duracao = render_jose.renderizar(Serie.abrir(pasta), int(parte), w, h, saida)
resultado = {"problemas": conferir_video(saida, w, h, duracao), "duracao": round(duracao, 2)}
print("RESULTADO " + json.dumps(resultado, ensure_ascii=False), flush=True)
