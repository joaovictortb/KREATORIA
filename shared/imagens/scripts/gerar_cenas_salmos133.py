# -*- coding: utf-8 -*-
"""Cenas SDXL do Reel Salmos 133:1 (sem rosto), 1 imagem por processo."""
import os, subprocess, sys, time

R = r"C:\Users\João\agentes\os-xilas\shared"
GEN = R + r"\imagens\scripts\gerar_imagem_sdxl.py"
CEN = R + r"\imagens\sdxl\cenas"
os.makedirs(CEN, exist_ok=True)
env = dict(os.environ)
for k, v in list(env.items()):
    if len(v) > 1 and v[0] == '"' and v[-1] == '"':
        env[k] = v[1:-1]
env["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

CEN_L = [
 ("sal_b0", "cinematic photograph, two wooden chairs side by side at a rustic kitchen table with two clay cups, soft morning window light, quiet home, 50mm lens, shallow depth of field, film grain, warm muted tones, no people"),
 ("sal_b1", "cinematic photograph, two wooden chairs turned away from each other in a dim room, a half open door, tense quiet atmosphere, late afternoon light, 35mm lens, film grain, muted desaturated tones, no people"),
 ("sal_b2", "cinematic photograph, a long rustic wooden table set with bread, wine and candles for a family meal, warm golden light, seen from above at an angle, 35mm lens, film grain, reverent peaceful mood, no people"),
 ("sal_b3a", "cinematic photograph, a family dining table with one wooden chair pulled out as if inviting someone to sit, steaming bowls, warm golden evening light, 35mm lens, film grain, cozy mood, no people"),
 ("sal_b3b", "cinematic photograph, a smartphone lying on a wooden table beside a coffee cup and an open Bible, warm window light, soft bokeh, 50mm lens, film grain, hopeful mood, no people"),
]
for cid, prompt in CEN_L:
    dst = CEN + "\\" + cid + ".png"
    if os.path.exists(dst):
        print("skip", cid, flush=True); continue
    for t in range(1, 4):
        time.sleep(6)
        r = subprocess.run([sys.executable, "-u", GEN, "--offload", "--steps", "30", "--cfg", "5.5", "--seed", "21",
                            "--w", "832", "--h", "1216", "--out", dst, "--prompt", prompt],
                           capture_output=True, text=True, env=env)
        if r.returncode == 0 and os.path.exists(dst):
            print("ok", cid, flush=True); break
        print("falhou", cid, t, r.returncode, (r.stderr or "")[-200:], flush=True)
        time.sleep(20)
    time.sleep(4)
print("FIM", flush=True)
