# -*- coding: utf-8 -*-
"""Gera as cenas em processos separados (1 imagem por processo), com pausa e retry.

O modelo do SDXL instavel em processo unico no Windows (access violation a partir da 2a imagem),
entao cada cena roda em um processo novo, igual aos testes que funcionaram.
"""
import json, os, subprocess, sys, time

HOME = os.environ["USERPROFILE"]
SCR = os.path.join(HOME, "agentes", "os-xilas", "shared", "imagens", "scripts")
CENAS = os.path.join(HOME, "agentes", "os-xilas", "shared", "imagens", "sdxl", "cenas")
GEN = os.path.join(SCR, "gerar_imagem_sdxl.py")
SPEC = os.path.join(SCR, "cenas_filho_prodigo_sdxl.json")
os.makedirs(CENAS, exist_ok=True)

env = dict(os.environ)
env["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

cenas = json.load(open(SPEC, encoding="utf-8"))
for c in cenas:
    dst = os.path.join(CENAS, c["id"] + ".png")
    if os.path.exists(dst):
        print("skip", c["id"], flush=True)
        continue
    for tent in range(1, 4):
        time.sleep(6)
        cmd = [sys.executable, "-u", GEN, "--offload", "--steps", "30", "--cfg", "5.5",
               "--seed", "7", "--w", "832", "--h", "1216", "--out", dst, "--prompt", c["prompt"]]
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if r.returncode == 0 and os.path.exists(dst):
            print("ok", c["id"], flush=True)
            break
        print("falhou", c["id"], "tent", tent, "rc", r.returncode, flush=True)
        time.sleep(20)
    else:
        print("DESISTIU", c["id"], flush=True)
    time.sleep(4)

print("FIM", sorted(f for f in os.listdir(CENAS) if f.endswith(".png")), flush=True)
