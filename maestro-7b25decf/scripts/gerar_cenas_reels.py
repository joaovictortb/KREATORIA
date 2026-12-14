# -*- coding: utf-8 -*-
"""Gera as 10 cenas (5 Rute + 5 Efesios) com SDXL local, 832x1216.

Cada cena roda em um processo novo (o torch 2.11 no Python 3.14 aqui as vezes
morre com access violation no load; um processo novo resolve). Retenta ate
--tries vezes por cena. Cena ja gerada e pulada.
"""
import json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(HERE, "gerar_imagem_sdxl.py")
SPEC = os.path.join(HERE, "cenas_reels_sdxl.json")
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "shared", "imagens", "sdxl", "cenas"))
os.makedirs(OUT, exist_ok=True)
TRIES = 4

cenas = json.load(open(SPEC, encoding="utf-8"))
falhas = []
for c in cenas:
    dst = os.path.join(OUT, c["id"] + ".png")
    if os.path.exists(dst) and os.path.getsize(dst) > 100000:
        print("skip", c["id"], flush=True)
        continue
    ok = False
    for t in range(1, TRIES + 1):
        cmd = [sys.executable, "-u", GEN, "--offload", "--steps", "30", "--cfg", "5.5",
               "--seed", "7", "--w", "832", "--h", "1216", "--out", dst,
               "--prompt", c["prompt"]]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode == 0 and os.path.exists(dst):
            print(c["id"], "ok", f"tentativa {t}", (p.stdout or "")[-90:].replace("\n", " "), flush=True)
            ok = True
            break
        print(c["id"], "falhou", f"tentativa {t}", "rc=", p.returncode, flush=True)
        time.sleep(2)
    if not ok:
        falhas.append(c["id"])
print("FIM geradas=", len(os.listdir(OUT)), "falhas=", falhas)
