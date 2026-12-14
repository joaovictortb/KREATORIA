
# -*- coding: utf-8 -*-
"""Pecas Facebook - Pagina "Reencontro em Familia | Fe e Lar"
perfil 1080x1080 | capa 820x312 (desktop) | capa 640x360 (mobile)
Marca: anel + cruz (emblema), render 4x e reducao LANCZOS.
"""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE  = r"C:\Users\João\agentes\os-xilas\shared\imagens"
FONTS = os.path.join(BASE, "fontes")
SS    = 4

CREAM    = (247, 238, 225)
CREAM_D  = (236, 220, 198)
ESPRESSO = (51, 36, 29)
TERRA    = (180, 85, 58)
GOLD     = (201, 160, 99)
GOLD_D   = (118, 87, 47)

def F(name, weight, size):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f

def fit(name, weight, text, maxw, start):
    size = int(start)
    while size > 8:
        f = F(name, weight, size)
        if f.getlength(text) <= maxw: return f
        size -= 1
    return F(name, weight, 9)

def fit_tracked(name, weight, text, maxw, start, tr_ratio):
    size = int(start)
    while size > 6:
        f = F(name, weight, size)
        tr = size * tr_ratio
        if f.getlength(text) + tr * (len(text) - 1) <= maxw: return f, tr
        size -= 1
    f = F(name, weight, 8)
    return f, 0.0

def tracked(d, cx, y, text, font, fill, tr):
    w = font.getlength(text) + tr * (len(text) - 1)
    x = cx - w / 2
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + tr

def ink(d, text, font, cx, top_ink, fill):
    b = d.textbbox((0, 0), text, font=font)
    w = b[2] - b[0]
    d.text((cx - w / 2 - b[0], top_ink - b[1]), text, font=font, fill=fill)
    return b[3] - b[1], w

def base_canvas(W, H, glow=(0.5, 0.35), glow_r=0.9):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = np.minimum(xx, W - 1 - xx) / (W * 0.5)
    dy = np.minimum(yy, H - 1 - yy) / (H * 0.5)
    v = np.clip(np.minimum(dx, dy) / 0.55, 0, 1) ** 1.3
    c0 = np.array(CREAM_D, dtype=np.float32); c1 = np.array(CREAM, dtype=np.float32)
    bg = c0[None, None, :] + (c1 - c0)[None, None, :] * v[:, :, None]
    gd = np.sqrt((xx / W - glow[0]) ** 2 + (yy / H - glow[1]) ** 2) / glow_r
    g = np.clip(1 - gd, 0, 1) ** 2 * 0.55
    bg = bg + (np.array([255, 250, 238], dtype=np.float32) - bg) * g[:, :, None]
    rng = np.random.default_rng(7)
    bg = bg + rng.normal(0, 1.6, (H, W, 1))
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), "RGB")

# ---------------- MARCA: anel + cruz + raios ----------------
def emblem(im, cx, top, s, rays=True):
    d = ImageDraw.Draw(im)
    r = s / 2.0
    lw = max(3, int(s * 0.030))
    d.ellipse([cx - r, top, cx + r, top + s], outline=TERRA, width=lw)
    r2 = r * 0.925
    d.ellipse([cx - r2, top + r - r2, cx + r2, top + r + r2], outline=GOLD, width=max(2, int(s * 0.009)))
    # cruz
    cw = s * 0.052
    vt, vb = top + s * 0.205, top + s * 0.795
    d.rectangle([cx - cw / 2, vt, cx + cw / 2, vb], fill=ESPRESSO)
    hw = s * 0.300
    hy = top + s * 0.355
    d.rectangle([cx - hw / 2, hy - cw / 2, cx + hw / 2, hy + cw / 2], fill=ESPRESSO)
    if rays:
        R0, R1 = r * 1.06, r * 1.20
        for ang in (-42, -21, 0, 21, 42):
            a = math.radians(ang)
            d.line([(cx + math.sin(a) * R0, top + r - math.cos(a) * R0),
                    (cx + math.sin(a) * R1, top + r - math.cos(a) * R1)],
                   fill=GOLD, width=max(2, int(s * 0.013)))
    return s * (1.20 if rays else 1.0)

def save(im, name, size):
    p = os.path.join(BASE, name)
    im.resize(size, Image.LANCZOS).convert("RGB").save(p, "PNG", optimize=True)
    return p

# ---------------- PERFIL 1080x1080 ----------------
W = 1080 * SS
R_SAFE = W * 0.458
s_emb = W * 0.400
gapA, gapB, gapC = W * 0.056, W * 0.030, W * 0.030
h_rule = W * 0.011
f1 = fit("PlayfairDisplay-var.ttf", "Bold", "Reencontro", W * 0.70, W * 0.18)
f2 = fit("PlayfairDisplay-Italic-var.ttf", "Medium Italic", "em Fam\u00edlia", W * 0.56, W * 0.115)
probe = Image.new("RGB", (10, 10))
dp = ImageDraw.Draw(probe)
b1 = dp.textbbox((0, 0), "Reencontro", font=f1)
b2 = dp.textbbox((0, 0), "em Fam\u00edlia", font=f2)
h1, h2 = b1[3] - b1[1], b2[3] - b2[1]
# ajuste da 2a linha ao circulo seguro do avatar
for _ in range(6):
    total = s_emb + gapA + h1 + gapB + h_rule + gapC + h2
    y2t = (W - total) / 2 + s_emb + gapA + h1 + gapB + h_rule + gapC
    dy = max(abs(y2t - W / 2), abs(y2t + h2 - W / 2))
    allowed = 2 * math.sqrt(max(1.0, R_SAFE ** 2 - dy ** 2))
    if b2[2] - b2[0] <= min(W * 0.62, allowed * 0.94):
        break
    f2 = fit("PlayfairDisplay-Italic-var.ttf", "Medium Italic", "em Fam\u00edlia",
             min(W * 0.62, allowed * 0.94) - 4, f2.size - 1)
    b2 = dp.textbbox((0, 0), "em Fam\u00edlia", font=f2)
    h2 = b2[3] - b2[1]
total = s_emb + gapA + h1 + gapB + h_rule + gapC + h2
y = (W - total) / 2
im = base_canvas(W, W, glow=(0.5, 0.30), glow_r=0.75)
emblem(im, W / 2, y, s_emb, rays=False)
d = ImageDraw.Draw(im)
y += s_emb + gapA
ink(d, "Reencontro", f1, W / 2, y, ESPRESSO)
y += h1 + gapB
d.line([(W / 2 - W * 0.055, y + h_rule / 2), (W / 2 + W * 0.055, y + h_rule / 2)], fill=GOLD, width=max(2, int(W * .004)))
y += h_rule + gapC
ink(d, "em Fam\u00edlia", f2, W / 2, y, TERRA)
print("perfil: fontes finais %.1f / %.1f px | total %.0f de %d" % (f1.size / SS, f2.size / SS, total, W))
p1 = save(im, "facebook-perfil-1080x1080.png", (1080, 1080))

# ---------------- CAPA ----------------
def cover(Wc, Hc):
    Wp, Hp = Wc * SS, Hc * SS
    fq1 = fit("PlayfairDisplay-var.ttf", "SemiBold", "Eu e a minha casa", Wp * 0.60, Hp * 0.13)
    fq2 = fit("PlayfairDisplay-Italic-var.ttf", "Medium Italic", "serviremos ao Senhor.", Wp * 0.64, Hp * 0.13)
    REF = "Josu\u00e9 24:15  \u00b7  Almeida Revista e Atualizada"
    fr, ftr = fit_tracked("Nunito-var.ttf", "SemiBold", REF, Wp * 0.62, Hp * 0.052, 0.05)
    s = Hp * 0.295
    probe = Image.new("RGB", (10, 10)); dp = ImageDraw.Draw(probe)
    q1, q2 = "Eu e a minha casa", "serviremos ao Senhor."
    b1 = dp.textbbox((0, 0), q1, font=fq1); b2 = dp.textbbox((0, 0), q2, font=fq2)
    b3 = dp.textbbox((0, 0), REF, font=fr)
    h1, h2 = b1[3] - b1[1], b2[3] - b2[1]
    h3 = b3[3] - b3[1] + fr.size * 0.02
    g1, gl, g2, g3 = Hp * 0.038, fq1.size * 0.20, Hp * 0.030, Hp * 0.028
    h_rule = Hp * 0.012
    h_emb = s * 1.20
    total = h_emb + g1 + h1 + gl + h2 + g2 + h_rule + g3 + h3
    y = (Hp - total) / 2
    im = base_canvas(Wp, Hp, glow=(0.5, 0.34), glow_r=0.9)
    d = ImageDraw.Draw(im)
    d.line([(Wp * 0.012, Hp * 0.5), (Wp * 0.145, Hp * 0.5)], fill=(224, 206, 180), width=max(2, int(Hp * .006)))
    d.line([(Wp * 0.855, Hp * 0.5), (Wp * 0.988, Hp * 0.5)], fill=(224, 206, 180), width=max(2, int(Hp * .006)))
    emblem(im, Wp / 2, y, s, rays=True)
    y += h_emb + g1
    ink(d, q1, fq1, Wp / 2, y, ESPRESSO)
    y += h1 + gl
    ink(d, q2, fq2, Wp / 2, y, TERRA)
    y += h2 + g2
    d.line([(Wp / 2 - Wp * 0.038, y + h_rule / 2), (Wp / 2 + Wp * 0.038, y + h_rule / 2)], fill=GOLD, width=max(2, int(Hp * .007)))
    y += h_rule + g3
    tracked(d, Wp / 2, y - b3[1], REF, fr, GOLD_D, ftr)
    print("capa %dx%d: versiculo %.1fpx, ref %.1fpx, anel %.0fpx, massa %.0f de %d" % (
        Wc, Hc, fq1.size / SS, fr.size / SS, s / SS, total, Hp))
    return im

p2 = save(cover(820, 312), "facebook-capa-820x312.png", (820, 312))
p3 = save(cover(640, 360), "facebook-capa-640x360.png", (640, 360))
for p in (p1, p2, p3):
    print(os.path.basename(p), Image.open(p).size, os.path.getsize(p))
