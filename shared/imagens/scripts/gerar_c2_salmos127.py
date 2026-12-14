# -*- coding: utf-8 -*-
"""Semana 1 - peças de feed/story com fundo em GRAVURA clássica de domínio público
(tratamento do Reel v2: sepia/saturação/contraste/brilho + gradiente quente + vinheta + grão).
Mesmo texto/referência das peças originais (gerar_semana1.py); só o fundo muda.
Grava com sufixo -gravura, sem sobrescrever as originais.
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visual_kit as vk

COMS = os.path.join(vk.BASE, 'comuns')
OUT  = os.path.join(vk.BASE,'carrossel-c2-salmos127'); os.makedirs(OUT,exist_ok=True)

ARC = 'Almeida Revista e Corrigida (ARC)'

# ---- cores do modo escuro (texto claro sobre gravura) ----
CREAM   = (247, 238, 225)
GOLD_L  = (232, 195, 154)   # ouro claro p/ kicker/ref/italic
GOLD    = vk.GOLD           # (201,160,99)
GOLD_D  = vk.GOLD_D
DARK    = (20, 12, 8)       # cor da vinheta/escurecimento
SHADOW  = (12, 8, 5)

SEPIA = np.array([
    [0.393, 0.769, 0.189],
    [0.349, 0.686, 0.168],
    [0.272, 0.534, 0.131],
], dtype=np.float32)


# ---------------- filtro CSS aproximado ----------------
def css_filter(arr):
    x = arr.astype(np.float32) / 255.0
    sep = x @ SEPIA.T
    x = x * (1 - 0.42) + sep * 0.42                      # sepia(0.42)
    luma = x @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    x = luma[..., None] + (x - luma[..., None]) * 0.85   # saturate(0.85)
    x = (x - 0.5) * 1.12 + 0.5                           # contrast(1.12)
    x = x * 0.82                                          # brightness(0.82)
    return np.clip(x, 0, 1)


def cover_crop(img, W, H, pos=(0.5, 0.42), zoom=1.0):
    iw, ih = img.size
    scale = max(W / iw, H / ih) * zoom
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    img = img.resize((nw, nh), Image.LANCZOS)
    left = min(max((nw - W) * pos[0], 0), nw - W)
    top = min(max((nh - H) * pos[1], 0), nh - H)
    return img.crop((int(left), int(top), int(left) + W, int(top) + H))


def _lerp_stops(stops, H):
    """stops: [(y_frac, alpha)] -> perfil 1D (H,) interpolado."""
    ys = np.array([s[0] for s in stops], dtype=np.float32)
    al = np.array([s[1] for s in stops], dtype=np.float32)
    y = np.linspace(0.0, 1.0, H).astype(np.float32)
    return np.interp(y, ys, al)


def warm_alpha(H):
    # gradiente vertical (mesma alma do Reel v2)
    stops = [(0.00, 0.50), (0.30, 0.08), (0.50, 0.38), (0.72, 0.72), (1.00, 0.93)]
    return _lerp_stops(stops, H)


def vignette_alpha(W, H):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / W - 0.5) / (0.78 / 2)
    ny = (yy / H - 0.40) / (0.62 / 2)
    r = np.sqrt(nx ** 2 + ny ** 2)
    v = np.clip((r - 0.40) / (1.0 - 0.40), 0, 1) ** 1.3
    return v * 0.72


def scrim_alpha(H, top=0.40):
    # escurecimento extra atrás do bloco de texto (garante legibilidade)
    stops = [(max(0.0, top - 0.02), 0.0), (top + 0.10, 0.45), (top + 0.45, 0.60), (0.95, 0.66)]
    return _lerp_stops(stops, H)


def gravura_bg(src, W, H, pos=(0.5, 0.35), zoom=1.0, seed=7, scrim_top=0.40):
    img = Image.open(os.path.join(COMS, src)).convert('RGB')
    bg = cover_crop(img, W, H, pos=pos, zoom=zoom)
    arr = np.asarray(bg).astype(np.float32)
    filt = css_filter(arr) * 255.0

    wa = warm_alpha(H)[:, None]
    va = vignette_alpha(W, H)
    sa = scrim_alpha(H, scrim_top)[:, None]
    A = 1.0 - (1.0 - wa) * (1.0 - va) * (1.0 - sa)   # combina escurecimentos
    D = np.array(DARK, dtype=np.float32)
    out = filt * (1 - A)[..., None] + D * A[..., None]

    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 1, (H, W, 1)).astype(np.float32) * (0.085 * 0.5 * 255.0)
    out = np.clip(out + noise, 0, 255)
    return Image.fromarray(out.astype(np.uint8), 'RGB')


# ---------------- texto (modo escuro) ----------------
def emblem_dark(im, cx, top, s):
    lg = Image.open(os.path.join(vk.BASE, 'emblema-margem-transp.png')).convert('RGBA')
    lg = lg.resize((int(s), int(s * lg.size[1] / lg.size[0])), Image.LANCZOS)
    im.paste(lg, (int(cx - lg.size[0] / 2), int(top)), lg)
    return s * 1.22


def _soft_shadow(im, cx, y_top, lines, f, lh, blur=6, alpha=130, off=(2, 4)):
    W, H = im.size
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(layer)
    for i, l in enumerate(lines):
        y = y_top + i * lh
        bb = sd.textbbox((0, 0), l, font=f)
        x = cx - (bb[2] - bb[0]) / 2 - bb[0]
        sd.text((x + off[0], y + off[1]), l, font=f, fill=SHADOW + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    rgba = im.convert('RGBA')
    rgba.alpha_composite(layer)
    return rgba.convert('RGB')


def _lines_shadow(im, d, cx, y_top, lines, f, fill, lh):
    im.paste(_soft_shadow(im, cx, y_top, lines, f, lh), (0, 0))
    h = 0
    for i, l in enumerate(lines):
        y = y_top + i * lh
        h = vk.draw_ink(d, cx, y, l, f, fill)
    return (len(lines) - 1) * lh + h


def stack_dark(im, items, band=(0.0, 1.0), ss=2):
    W, H = im.size
    d = ImageDraw.Draw(im)
    maxw = W * 0.80
    ops = []
    for it in items:
        k = it[0]
        if k == 'emblem':
            s = it[1] * W
            ops.append(('emblem', s, s * 1.22))
        elif k == 'kicker':
            text = it[1].upper(); size = it[2] * ss
            f = vk.fit('Nunito-var.ttf', 'Bold', text, maxw, size); tr = f.size * 0.16
            ops.append(('kicker', text, f, tr, f.size * 1.5))
        elif k == 'title':
            text = it[1]; size = it[3] if len(it) > 3 else 96 * ss
            ml = it[4] if len(it) > 4 else 4
            f, ls = vk.fit_wrap('PlayfairDisplay-var.ttf', 'Bold', text, maxw, size, ml, 48 * ss)
            ops.append(('lines', ls, f, CREAM, f.size * 1.16, len(ls) * f.size * 1.16))
        elif k == 'italic':
            text = it[1]; size = it[3] if len(it) > 3 else 76 * ss
            f, ls = vk.fit_wrap('PlayfairDisplay-Italic-var.ttf', 'Medium Italic', text, maxw, size,
                                it[4] if len(it) > 4 else 3, 40 * ss)
            ops.append(('lines', ls, f, GOLD_L, f.size * 1.18, len(ls) * f.size * 1.18))
        elif k == 'verse':
            text = it[1]; size = it[2] * ss; ml = it[3] if len(it) > 3 else 6
            f, ls = vk.fit_wrap('PlayfairDisplay-var.ttf', 'Bold', text, maxw, size, ml, 48 * ss)
            ops.append(('lines', ls, f, CREAM, f.size * 1.20, len(ls) * f.size * 1.20))
        elif k == 'body':
            text = it[1]; size = it[2] * ss; ml = it[4] if len(it) > 4 else 8
            f, ls = vk.fit_wrap('Nunito-var.ttf', 'SemiBold', text, maxw, size, ml, 30 * ss)
            ops.append(('lines', ls, f, CREAM, f.size * 1.42, len(ls) * f.size * 1.42))
        elif k == 'ref':
            text = it[1].upper(); size = it[2] * ss
            f = vk.fit('Nunito-var.ttf', 'Bold', text, maxw, size); tr = f.size * 0.14
            ops.append(('kicker', text, f, tr, f.size * 1.5))
        elif k == 'rule':
            ops.append(('rule', it[1] * W, max(2, int(W * 0.0022))))
        elif k == 'gap':
            ops.append(('gap', it[1] * H))
    total = sum(o[-1] for o in ops)
    top = band[0] * H + ((band[1] - band[0]) * H - total) / 2.0
    y = top
    for o in ops:
        k = o[0]
        if k == 'emblem':
            emblem_dark(im, W / 2, y, o[1])
        elif k == 'kicker':
            vk.draw_tracked(d, W / 2, y, o[1], o[2], GOLD_L, o[3])
        elif k == 'lines':
            _lines_shadow(im, d, W / 2, y, o[1], o[2], o[3], o[4])
        elif k == 'rule':
            yy = y + o[2]
            d.line([(W / 2 - o[1] / 2, yy), (W / 2 + o[1] / 2, yy)], fill=GOLD, width=o[2])
        y += o[-1]
    return top, total


def dots(im, idx, total):
    W, H = im.size
    d = ImageDraw.Draw(im)
    r = int(W * 0.0065); gap = int(W * 0.028)
    y = int(H * 0.918) if H < W * 1.5 else int(H * 0.905)
    for i in range(total):
        cx = W / 2 - (total - 1) * gap / 2 + i * gap
        d.ellipse([cx - r, y - r, cx + r, y + r],
                  fill=(GOLD_D if i == idx else (219, 202, 178)))


def gravura_piece(name, src, items, cta=None, band=(0.40, 0.90), cta_y=0.92,
                  idx=None, tot=None, pos=(0.5, 0.35), zoom=1.0, size=(1080, 1350), ss=2, scrim_top=0.40, cta_size=38):
    W, H = size; Wp, Hp = W * ss, H * ss
    im = gravura_bg(src, Wp, Hp, pos=pos, zoom=zoom, scrim_top=scrim_top)
    top, total = stack_dark(im, items, band=band, ss=ss)
    d = ImageDraw.Draw(im)
    if cta:
        f, ls = vk.fit_wrap('Nunito-var.ttf', 'SemiBold', cta, Wp * 0.78, cta_size * ss, 2, 28 * ss)
        _lines_shadow(im, d, Wp / 2, Hp * cta_y, ls, f, GOLD_L, f.size * 1.32)
    vk.hairline_frame(im)
    im = im.resize((W, H), Image.LANCZOS).convert('RGB')
    if tot:
        dots(im, idx, tot)
    p = os.path.join(OUT, name)
    im.save(p, 'PNG', optimize=True)
    bandh = (band[1] - band[0]) * Hp
    flag = 'ok' if total <= bandh else 'ESTOUROU %.0f' % ((total - bandh) / ss)
    print('%-62s h=%4.0f/%4.0f %s %5.0f KB' % (name, total / ss, bandh / ss, flag, os.path.getsize(p) / 1024))
    return p

P='2026-12-05_versiculo_salmos-127-1_carrossel-%02d-feed-1080x1350.png'
HO='dehooch_interior.jpg'
gravura_piece(P%1, HO, [
    ('emblem', 0.120), ('gap', 0.016), ('kicker', 'Vers\u00edculo do dia \u00b7 Salmos 127', 24), ('gap', 0.030),
    ('title', 'D\u00e1 pra trabalhar muito por uma casa e esquecer do principal.', None, 164, 5),
    ], band=(0.34, 0.90), tot=6, idx=0, pos=(0.5,0.5), scrim_top=0.5)
gravura_piece(P%2, HO, [
    ('kicker', 'Salmos 127:1', 24), ('gap', 0.045),
    ('verse', '\u201cSe o Senhor n\u00e3o edificar a casa,', 104, 4),
    ], band=(0.30, 0.80), tot=6, idx=1, pos=(0.3,0.5), zoom=1.3, scrim_top=0.2)
gravura_piece(P%3, HO, [
    ('verse', 'em v\u00e3o trabalham os que edificam;\u2026\u201d', 88, 4), ('gap', 0.030),
    ('rule', 0.12), ('gap', 0.022), ('ref', 'Salmos 127:1', 27), ('gap', 0.008), ('ref', ARC, 17),
    ], band=(0.30, 0.80), tot=6, idx=2, pos=(0.75,0.5), zoom=1.3, scrim_top=0.2)
gravura_piece(P%4, 'jansteen_familia_oracao.jpg', [
    ('title', 'Casa n\u00e3o \u00e9 s\u00f3 tijolo e agenda cheia.', None, 190, 4), ('gap', 0.030),
    ('body', '\u00c9 ora\u00e7\u00e3o junto, perd\u00e3o r\u00e1pido, Deus no centro.', 52, None, 3), ('gap', 0.030), ('rule', 0.10),
    ], band=(0.40, 0.90), tot=6, idx=3, pos=(0.5,0.4))
gravura_piece(P%5, 'durer_maos_oracao.jpg', [
    ('title', 'Hoje: junte a fam\u00edlia por 1 minuto e ore pela sua casa.', None, 184, 5), ('gap', 0.030), ('rule', 0.10),
    ], band=(0.40, 0.90), tot=6, idx=4, pos=(0.5,0.42))
gravura_piece(P%6, 'jansteen_familia_oracao.jpg', [
    ('emblem', 0.170), ('gap', 0.030), ('kicker', 'Guarde isso', 23), ('gap', 0.040),
    ('title', 'Salve pra lembrar. Envie pra quem est\u00e1 construindo um lar.', None, 176, 5), ('gap', 0.026),
    ('italic', 'Comente am\u00e9m', None, 112, 2),
    ], band=(0.14, 0.86), tot=6, idx=5, pos=(0.5,0.4), scrim_top=0.05)

# rodape fixo: @ a esquerda, referencia a direita
from PIL import ImageDraw
for n in range(1, 7):
    p = os.path.join(OUT, P % n)
    im = Image.open(p).convert('RGB'); d = ImageDraw.Draw(im)
    f = vk.fit('Nunito-var.ttf', 'SemiBold', '@reencontroemfamilia', 400, 26)
    d.text((90, 1250), '@reencontroemfamilia', font=f, fill=GOLD_L)
    r = 'Salmos 127:1 \u00b7 ARC'; bb = d.textbbox((0, 0), r, font=f)
    d.text((1080 - 90 - (bb[2] - bb[0]), 1250), r, font=f, fill=GOLD_L)
    im.save(p, 'PNG', optimize=True)
