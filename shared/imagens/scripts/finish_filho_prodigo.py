# -*- coding: utf-8 -*-
"""Filho pródigo: cenas SDXL -> media/cenaN.jpg, render, pad (ter_pad -6 dB), reencode <50MB, capa, contact sheet."""
import os, subprocess, sys, shutil
from PIL import Image

R = r"C:\Users\João\agentes\os-xilas\shared"
P = R + r"\video\reel-filho-prodigo"
CEN = R + r"\imagens\sdxl\cenas"
PAD = R + r"\imagens\scripts\ter_pad.wav"
env = dict(os.environ)
for k, v in list(env.items()):
    if len(v) > 1 and v[0] == '"' and v[-1] == '"':
        env[k] = v[1:-1]
step = sys.argv[1] if len(sys.argv) > 1 else "all"

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, **kw)
    print(" ".join(cmd[:3]), "rc", r.returncode, (r.stderr or "")[-300:])
    return r

if step in ("all", "img"):
    for i in range(6):
        im = Image.open(f"{CEN}\\filho_b{i}.png").convert("RGB")
        im.save(f"{P}\\media\\cena{i}.jpg", quality=93)
    shutil.copy(R + r"\video\reel-rute-v7\package.json", P + r"\package.json")
if step in ("all", "render"):
    os.makedirs(P + r"\renders", exist_ok=True)
    r = run([r"C:\Program Files\nodejs\npx.CMD", "--yes", "hyperframes@0.10.10", "render", ".", "-o",
             "renders/reel-filho-prodigo.mp4", "-q", "delivery"], cwd=P)
    print(r.stdout[-600:])
if step in ("all", "pad"):
    src = P + r"\renders\reel-filho-prodigo.mp4"
    out = P + r"\renders\reel-filho-prodigo-pad.mp4"
    run(["ffmpeg", "-y", "-i", src, "-stream_loop", "-1", "-i", PAD, "-filter_complex",
         "[1:a]volume=-6dB[p];[0:a][p]amix=inputs=2:duration=first:normalize=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])
    print(os.path.getsize(out) / 1e6, "MB")
