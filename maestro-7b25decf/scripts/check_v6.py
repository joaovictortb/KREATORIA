# -*- coding: utf-8 -*-
"""Extrai quadros dos reels v6 e mede: brilho do quadro 0, caixa do kicker (1 linha?) e durações."""
import os, sys, json, subprocess, tempfile
from PIL import Image

DEST = r"C:\Users\João\agentes\os-xilas\maestro-7b25decf\reels"
OUT = os.path.join(DEST, "frames_v6")
os.makedirs(OUT, exist_ok=True)

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def dur(path):
    r = run(["ffprobe","-v","error","-show_entries","format=duration","-of","json",path])
    return float(json.loads(r.stdout)["format"]["duration"])

def frame(path, t, name):
    out = os.path.join(OUT, name)
    r = run(["ffmpeg","-v","error","-y","-ss",str(t),"-i",path,"-frames:v","1",out])
    if not os.path.exists(out):
        print("FRAME_FAIL", name, r.stderr[:300]); return None
    return out

def bright(path, box=None):
    im = Image.open(path).convert('L')
    if box: im = im.crop(box)
    px = list(im.getdata())
    return round(sum(px)/len(px), 1)

def dark_box_rows(path, y0=380, y1=640, x0=120, x1=960, thr=60):
    """Detecta a faixa escura (caixa do kicker) e devolve altura em px e nº de linhas de texto claras dentro."""
    im = Image.open(path).convert('L').crop((x0,y0,x1,y1))
    w,h = im.size; px = im.load()
    rows = []
    for y in range(h):
        dark = sum(1 for x in range(0,w,3) if px[x,y] < thr)
        light = sum(1 for x in range(0,w,3) if px[x,y] > 150)
        rows.append((dark, light))
    # faixa escura = linhas com >35% pixels escuros
    band = [y for y,(d,l) in enumerate(rows) if d > (w/3)*0.35]
    # linhas de texto claro dentro da faixa
    text_rows = 0; inside=False
    for y,(d,l) in enumerate(rows):
        if y in band and l > (w/3)*0.04:
            if not inside: text_rows += 1; inside = True
        else:
            inside = False
    if not band: return None
    return {"band_top": y0+min(band), "band_bottom": y0+max(band), "band_h": max(band)-min(band)+1, "text_lines": text_rows}

checks = [
    ("reel-efesios-v6-pad.mp4", 35.1, {"0": 0.0, "1": 1.0, "26": 26.0, "7": 7.5}),
    ("reel-rute-v6-pad.mp4", 39.8, {"0": 0.0, "1": 1.0, "31": 31.0}),
]
for fname, expect, times in checks:
    p = os.path.join(DEST, fname)
    if not os.path.exists(p):
        print("MISSING", p); continue
    d = dur(p)
    print("====", fname, "dur", round(d,2), "esperado", expect, "OK" if abs(d-expect) < 0.6 else "DIFERENTE")
    for tag, t in times.items():
        img = frame(p, t, f"{fname[:-8]}_t{tag}.png")
        if not img: continue
        b = bright(img)
        info = dark_box_rows(img)
        print(f"  t={tag:>3}s brilho_medio={b} caixa_kicker={info}")
print("OUT", OUT)
