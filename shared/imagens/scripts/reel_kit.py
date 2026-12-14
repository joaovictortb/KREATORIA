# -*- coding: utf-8 -*-
"""reel_kit - cenarios gerados por codigo (sem IA generativa de imagem, sem rostos)
para os Reels 9:16 do @reencontroemfamilia. Paleta do guia-visual.md.
"""
import os, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visual_kit as vk

CREAM = (247, 238, 225)
GOLD_L = (232, 195, 154)
ESPRESSO = (51, 36, 29)


def lerp_stops(t, stops):
    # t: (H,1) 0..1 ; stops: [(pos,(r,g,b)),...]
    out = np.zeros((t.shape[0], 3), dtype=np.float32)
    ps = [s[0] for s in stops]
    cs = [np.array(s[1], dtype=np.float32) for s in stops]
    out[:] = cs[0]
    for i in range(1, len(stops)):
        m = (t[:, 0] >= ps[i - 1])
        f = np.clip((t[:, 0] - ps[i - 1]) / max(1e-6, ps[i] - ps[i - 1]), 0, 1)[:, None]
        out = np.where(m[:, None], cs[i - 1] + (cs[i] - cs[i - 1]) * f, out)
    return out


def smooth_curve(x, amps, freqs, phases):
    y = np.zeros_like(x)
    for a, f, p in zip(amps, freqs, phases):
        y = y + a * np.sin(f * math.pi * x + p)
    return y


def scene(W=1080, H=1920, sky=None, horizon=0.62, sun=(0.5, 0.62), sun_r=0.085,
          sun_amt=0.95, ground=(58, 42, 34), road=None, road_col=(236, 220, 198),
          rays=True, particles=90, hills=(0.020, 0.030, 0.012), seed=3,
          vignette=0.55, scrim_top=0.34):
    sky = sky or [(0.00, (74, 40, 31)), (0.30, (140, 68, 50)), (0.52, (196, 118, 78)),
                  (0.62, (232, 179, 133)), (1.00, (232, 179, 133))]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = (yy / H).astype(np.float32)
    cols = lerp_stops(t, sky)
    img = np.repeat(cols[:, None, :], W, axis=1)

    # sol / brilho quente
    sx, sy = sun[0] * W, sun[1] * H
    rr = sun_r * W
    dist = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2) / rr
    glow = np.clip(1 - dist, 0, 1) ** 1.8 * sun_amt
    disc = np.clip(1 - dist * 2.2, 0, 1) ** 0.55 * sun_amt
    warm = np.array([255, 246, 228], dtype=np.float32)
    img = img + (warm - img) * np.clip(glow * 0.65 + disc, 0, 1)[:, :, None]

    # raios de luz
    if rays:
        ang = np.arctan2(yy - sy, xx - sx)
        rl = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2) / W
        bands = (np.sin(ang * 9.0) * 0.5 + 0.5) ** 3
        fall = np.clip(1 - rl / 0.95, 0, 1) ** 1.5
        img = img + (warm - img) * (bands * fall * 0.14)[:, :, None]

    # chao / serras
    hz = int(horizon * H)
    x = (xx[0, :] / W)
    curve = smooth_curve(x, hills, [1.0, 2.3, 4.1], [0.4, 1.9, 3.2])
    line = hz + curve * H * 0.06
    mask = yy > line[None, :]
    img = np.where(mask[:, :, None], np.array(ground, dtype=np.float32)[None, None, :], img)
    # brilho do sol no chao perto do horizonte
    near = np.clip(1 - np.abs(yy - line[None, :]) / (H * 0.05), 0, 1) * np.clip(1 - np.abs(xx - sx) / (W * 0.55), 0, 1)
    img = img + (np.array([210, 160, 120], dtype=np.float32) - img) * (np.clip(near, 0, 1) * 0.45 * mask)[:, :, None]

    # estrada
    if road is not None:
        x0 = road[0] * W              # x no horizonte
        w0 = road[1] * W              # largura no horizonte
        w1 = road[2] * W              # largura na base
        ybot = H
        yy2 = np.clip(yy, line[None, :], ybot)
        span = np.clip((yy2 - line[None, :]) / (ybot - line[None, :]), 0, 1)
        cx = x0 + (road[3] * W - x0) * span ** 1.25
        half = (w0 + (w1 - w0) * span ** 1.15) / 2
        d = np.abs(xx - cx) / np.maximum(half, 1)
        rm = np.clip(1 - d, 0, 1)
        rm = np.clip((rm - 0.15) / 0.85, 0, 1) ** 0.7 * mask
        img = img + (np.array(road_col, dtype=np.float32) - img) * (rm * 0.72)[:, :, None]

    # particulas de poeira
    rng = np.random.default_rng(seed)
    for _ in range(particles):
        px, py = rng.uniform(0, W), rng.uniform(hz * 0.45, H * 0.95)
        r = rng.uniform(1.5, 5.0)
        a = rng.uniform(0.06, 0.28)
        dd = np.sqrt((xx - px) ** 2 + (yy - py) ** 2)
        img = img + (np.array([255, 244, 224], dtype=np.float32) - img) * (np.clip(1 - dd / (r * 6), 0, 1) ** 2 * a)[:, :, None]

    # vinheta
    nd = np.sqrt(((xx / W - 0.5) * 1.05) ** 2 + ((yy / H - 0.5) * 1.0) ** 2)
    vig = np.clip(nd / 0.72, 0, 1) ** 2 * vignette
    img = img * (1 - vig)[:, :, None]

    # scrim no topo (legibilidade do texto)
    if scrim_top > 0:
        st = np.clip(1 - (yy / H) / 0.55, 0, 1) ** 1.4 * scrim_top
        img = img * (1 - st)[:, :, None]

    img = np.clip(img + rng.normal(0, 1.4, (H, W, 1)), 0, 255).astype(np.uint8)
    return Image.fromarray(img, 'RGB')


def scrim_blob(im, box, strength=0.42, feather=1.0):
    """Escurece suavemente uma area oval para o texto respirar."""
    W, H = im.size
    arr = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx = (box[0] + box[2]) / 2; cy = (box[1] + box[3]) / 2
    rx = (box[2] - box[0]) / 2 * feather; ry = (box[3] - box[1]) / 2 * feather
    d = np.sqrt(((xx - cx) / max(rx, 1)) ** 2 + ((yy - cy) / max(ry, 1)) ** 2)
    m = np.clip(1 - d, 0, 1) ** 1.1 * strength
    arr = arr * (1 - m)[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')


def shadow_text(im, xy, text, font, fill, blur=14, alpha=170, off=(0, 3)):
    W, H = im.size
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.text((xy[0] + off[0], xy[1] + off[1]), text, font=font, fill=(20, 12, 8, alpha))
    ov = ov.filter(ImageFilter.GaussianBlur(blur))
    im.paste(Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'), (0, 0))
    ImageDraw.Draw(im).text(xy, text, font=font, fill=fill)


def text_frame(im, blocks, band=(0.17, 0.60), cx=None, ss=2, scrim=0.40, gap_frac=0.022):
    """blocks: [(kind, text, size1080, color, maxlines)] kind: big|small|kicker"""
    W, H = im.size
    cx = W / 2 if cx is None else cx * W
    d = ImageDraw.Draw(im)
    maxw = W * 0.82
    ops = []
    for kind, text, size, color, ml in blocks:
        if kind == 'big':
            f, ls = vk.fit_wrap('PlayfairDisplay-var.ttf', 'Bold', text, maxw, size * ss, ml, 48 * ss)
            lh = f.size * 1.16
        elif kind == 'small':
            f, ls = vk.fit_wrap('Nunito-var.ttf', 'SemiBold', text, maxw * 0.92, size * ss, ml, 26 * ss)
            lh = f.size * 1.36
        else:
            t = text.upper()
            f = vk.fit('Nunito-var.ttf', 'Bold', t, maxw, size * ss)
            ls = [t]; lh = f.size * 1.5
        ops.append([f, ls, color, lh])
    total = sum(len(o[1]) * o[3] for o in ops) + gap_frac * H * (len(ops) - 1)
    top = band[0] * H + ((band[1] - band[0]) * H - total) / 2.0
    # area do texto para o scrim
    box = [cx - maxw * 0.58, top - total * 0.08, cx + maxw * 0.58, top + total * 1.12]
    if scrim:
        im = scrim_blob(im, box, strength=scrim, feather=1.25)
        d = ImageDraw.Draw(im)
    y = top
    for f, ls, color, lh in ops:
        for l in ls:
            b = d.textbbox((0, 0), l, font=f)
            tw = b[2] - b[0]; th = b[3] - b[1]
            xpos = cx - tw / 2 - b[0]
            ypos = y - b[1]
            if len(l) > 2:
                shadow_text(im, (xpos, ypos), l, f, color)
                d = ImageDraw.Draw(im)
            y += lh
        y += gap_frac * H
    return im, (top, total)


def chrome(im, emblem_size=0.082, handle=True):
    W, H = im.size
    d = ImageDraw.Draw(im)
    vk.emblem(im, W / 2, H * 0.075, W * emblem_size, rays=False, ring=(220, 150, 120))
    if handle:
        fh = vk.fit('Nunito-var.ttf', 'SemiBold', vk.HANDLE, W * 0.5, int(W * 0.028))
        vk.draw_tracked(d, W / 2, H * 0.945, vk.HANDLE, fh, (247, 238, 225), fh.size * 0.06)
    return im
