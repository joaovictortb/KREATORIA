# -*- coding: utf-8 -*-
"""Cenas SDXL do Reel Filipenses 4:6 (sem rosto), 1 imagem por processo."""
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
 ("fil_b0", "cinematic photograph, early morning light through a window onto a rustic wooden table with an open old Bible and a steaming clay cup, quiet home, soft golden sunrise, 50mm lens, shallow depth of field, film grain, warm muted tones, peaceful hopeful mood, no people"),
 ("fil_b1", "cinematic photograph, a cluttered wooden kitchen table with scattered papers and envelopes, a small child's toy, car keys and a closed notebook, tired heavy atmosphere, dim late afternoon light, 50mm lens, film grain, muted desaturated warm tones, no people"),
 ("fil_b2", "cinematic photograph, an old open parchment scroll and an inkwell with a quill on a rustic wooden desk, warm candlelight, soft shadows, dusty air, 85mm lens, shallow depth of field, film grain, muted earth tones, reverent mood, biblical era, no people"),
 ("fil_b3a", "cinematic close-up photograph, weathered hands folded in prayer resting on an open Bible, faces not visible, warm golden window light, soft bokeh, 85mm lens, shallow depth of field, film grain, tender reverent mood"),
 ("fil_b3b", "cinematic photograph, a warm family home dining table seen from the doorway, several empty wooden chairs, a lit candle and bread on the table, golden evening light through the window, 35mm lens, film grain, cozy peaceful mood, no people"),
 ("fil_b4", "cinematic photograph, a small house on a green hill at sunrise, warm light coming from the windows, soft mist, a dirt path leading to the door, 35mm lens, film grain, peaceful hopeful mood, no people"),
]
for cid, prompt in CEN_L:
    dst = CEN + "\\" + cid + ".png"
    if os.path.exists(dst):
        print("skip", cid, flush=True); continue
    for t in range(1, 4):
        time.sleep(6)
        r = subprocess.run([sys.executable, "-u", GEN, "--offload", "--steps", "30", "--cfg", "5.5", "--seed", "7",
                            "--w", "832", "--h", "1216", "--out", dst, "--prompt", prompt],
                           capture_output=True, text=True, env=env)
        if r.returncode == 0 and os.path.exists(dst):
            print("ok", cid, flush=True); break
        print("falhou", cid, t, r.returncode, (r.stderr or "")[-200:], flush=True)
        time.sleep(20)
    time.sleep(4)
print("FIM", flush=True)
