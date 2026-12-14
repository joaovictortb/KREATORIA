# -*- coding: utf-8 -*-
"""Retoma a parte 5 depois da queda do Voice Studio (11/12): narração + montagem, com a trava da GPU."""
import os, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
from estudio.gpu import trava_gpu
from estudio.servidor_voz import voz_ligada

with trava_gpu("jonas p5 narração"):
    with voz_ligada():
        subprocess.run([sys.executable, "narr_vox.py", "5"], cwd=AQUI, check=True)
subprocess.run([sys.executable, "build_p.py", "5"], cwd=AQUI, check=True)
print("FIM 0", flush=True)
