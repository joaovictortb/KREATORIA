# -*- coding: utf-8 -*-
"""Gera um lote de cenas bíblicas com SDXL local e monta um contact sheet."""
import subprocess, sys, os, json

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(SCRIPTS, "gerar_imagem_sdxl.py")
OUTDIR = r"C:\Users\João\agentes\os-xilas\shared\imagens\teste-sdxl\lote1"
os.makedirs(OUTDIR, exist_ok=True)

BASE = ("cinematic photograph, biblical era Palestine, {s}, warm golden light, film grain, "
        "muted earthy tones, shallow depth of field, 85mm lens, epic and reverent atmosphere, no text, no watermark, {extra}")
NEG = "text, watermark, logo, modern clothing, cars, people faces, deformed hands, cartoon, painting, oversaturated"

CENAS = [
    ("rute_01_campo", "ancient wheat field at golden hour, dusty dirt road leading to a small stone village, god rays through wheat stalks", "no people"),
    ("rute_02_maos", "close-up of weathered hands holding freshly cut wheat sheaves, straw and dust in the air", "hands only"),
    ("rute_03_estrada", "two women seen from behind walking on a dusty road, simple linen robes and head shawls, carrying small bundles", "back view, faces not visible"),
    ("rute_04_vila", "stone houses of an ancient village at dusk, oil lamps glowing in doorways, hills behind", "no people"),
    ("rute_05_noite", "vast starry night sky over harvested fields and olive trees, milky way, silhouettes of hills", "no people"),
    ("rute_06_espigas", "single ear of wheat in sharp focus against a blurred sunlit field, dust particles in the light", "macro"),
]

imgs = []
for nome, cena, extra in CENAS:
    out = os.path.join(OUTDIR, nome + ".png")
    prompt = BASE.format(s=cena, extra=extra)
    cmd = [sys.executable, "-u", GEN, "--offload", "--steps", "28", "--seed", "7",
           "--out", out, "--prompt", prompt, "--negative", NEG]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    ok = os.path.exists(out)
    print(nome, "ok" if ok else "FALHOU", p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr[-300:], flush=True)
    if ok:
        imgs.append(out)

# contact sheet 3x2
from PIL import Image
if imgs:
    cols, rows = 3, 2
    tw, th = 540, 790
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
    for i, f in enumerate(imgs[:6]):
        im = Image.open(f).convert("RGB").resize((tw, th), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sp = r"C:\Users\João\agentes\os-xilas\shared\imagens\teste-sdxl\contact_rute.png"
    sheet.save(sp, quality=92)
    print("SHEET", sp, flush=True)
