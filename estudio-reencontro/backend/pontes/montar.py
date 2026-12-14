"""Roda com o Python do pipeline: monta um formato e confere o resultado.

Uso: python montar.py <pasta da série> <parte> <largura> <altura> <saida.mp4>
Última linha da saída: RESULTADO {"problemas": [...], "duracao": segundos}
"""

import json
import sys

from estudio.qualidade import conferir_video
from estudio.render_jose import renderizar
from estudio.serie import Serie

pasta, parte, largura, altura, saida = sys.argv[1:]
w, h = int(largura), int(altura)
duracao = renderizar(Serie.abrir(pasta), int(parte), w, h, saida)
resultado = {"problemas": conferir_video(saida, w, h, duracao), "duracao": round(duracao, 2)}
print("RESULTADO " + json.dumps(resultado, ensure_ascii=False), flush=True)
