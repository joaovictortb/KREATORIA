# -*- coding: utf-8 -*-
"""Folha de contato das cenas v11 (vertical e horizontal). Uso: python folha_v11.py"""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "p1", "img")
def sheet(fmt, out, tw, th, cols=6):
    rows = 2
    W = cols * tw + (cols + 1) * 8; H = rows * (th + 30) + (rows + 1) * 8
    canvas = Image.new("RGB", (W, H), (20, 20, 20))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 22)
    except Exception:
        font = ImageFont.load_default()
    for i in range(1, 12):
        p = os.path.join(IMG, f"cena{i:02d}_v11_{fmt}.png")
        r, c = divmod(i - 1, cols)
        x = 8 + c * (tw + 8); y = 8 + r * (th + 30 + 8)
        d.text((x, y), f"cena {i:02d}", fill=(255, 200, 71), font=font)
        if os.path.exists(p):
            im = Image.open(p).convert("RGB"); im.thumbnail((tw, th))
            canvas.paste(im, (x, y + 30))
    canvas.save(out, quality=90)
    print("saved", out)
sheet("v", os.path.join(IMG, "folha_v11_v.jpg"), 200, 300)
sheet("h", os.path.join(IMG, "folha_v11_h.jpg"), 300, 169)
