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
OUT  = vk.OUT  # semana1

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
    d = ImageDraw.Draw(im)
    r = s / 2.0
    lw = max(3, int(s * 0.030))
    d.ellipse([cx - r, top, cx + r, top + s], outline=GOLD_L, width=lw)
    r2 = r * 0.925
    d.ellipse([cx - r2, top + r - r2, cx + r2, top + r + r2], outline=GOLD, width=max(2, int(s * 0.009)))
    cw = s * 0.052
    vt, vb = top + s * 0.205, top + s * 0.795
    d.rectangle([cx - cw / 2, vt, cx + cw / 2, vb], fill=CREAM)
    hw = s * 0.300
    hy = top + s * 0.355
    d.rectangle([cx - hw / 2, hy - cw / 2, cx + hw / 2, hy + cw / 2], fill=CREAM)
    R0, R1 = r * 1.06, r * 1.22
    for ang in (-46, -23, 0, 23, 46):
        a = math.radians(ang)
        d.line([(cx + math.sin(a) * R0, top + r - math.cos(a) * R0),
                (cx + math.sin(a) * R1, top + r - math.cos(a) * R1)], fill=GOLD_L, width=max(2, int(s * 0.013)))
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


# ================= SEGUNDA 07/12 - versículo do dia =================
gravura_piece('2026-12-07_versiculo_josue-24-15_feed-1080x1350-gravura.png',
    'claeissins_familia_graca.jpg', [
        ('emblem', 0.105), ('gap', 0.018), ('kicker', 'Versículo do dia', 23), ('gap', 0.055),
        ('verse', 'Eu e a minha casa serviremos ao Senhor.', 112, 3), ('gap', 0.030),
        ('rule', 0.13), ('gap', 0.022), ('ref', 'Josué 24:15', 27), ('gap', 0.008), ('ref', ARC, 17),
    ], cta='Salve e compartilhe com alguém da sua casa.', band=(0.20, 0.90), scrim_top=0.16, pos=(0.5, 0.18))

# ================= QUARTA 09/12 - oração da manhã (carrossel 4) =================
gravura_piece('2026-12-09_oracao-da-manha_carrossel-01-feed-1080x1350-gravura.png',
    'millet_angelus.jpg', [
        ('emblem', 0.115), ('gap', 0.040),
        ('title', 'Oração da manhã', vk.ESPRESSO, 118, 2), ('gap', 0.030),
        ('italic', 'comece o dia falando com Deus antes de falar com o mundo', vk.TERRA, 58, 3),
        ('gap', 0.035), ('rule', 0.11),
    ], cta='arraste para o lado', band=(0.42, 0.90), cta_y=0.87, tot=4, idx=0, pos=(0.5, 0.42))

gravura_piece('2026-12-09_oracao-da-manha_carrossel-02-feed-1080x1350-gravura.png',
    'durer_maos_oracao.jpg', [
        ('kicker', 'Palavra da manhã', 22), ('gap', 0.045),
        ('verse', 'Pela manhã, ouvirás a minha voz, ó Senhor…', 96, 4), ('gap', 0.030),
        ('rule', 0.12), ('gap', 0.022), ('ref', 'Salmos 5:3', 27), ('gap', 0.008), ('ref', ARC, 17),
    ], band=(0.45, 0.90), tot=4, idx=1, pos=(0.5, 0.42))

gravura_piece('2026-12-09_oracao-da-manha_carrossel-03-feed-1080x1350-gravura.png',
    'jansteen_familia_oracao.jpg', [
        ('emblem', 0.080), ('gap', 0.020), ('kicker', 'Oração sugerida', 21), ('gap', 0.040),
        ('italic', 'Pai, entrego a Ti este dia. Vai à frente de cada passo, guarda a minha casa e enche o meu coração de paz. Amém.', vk.ESPRESSO, 78, 8),
        ('gap', 0.030), ('rule', 0.10),
    ], band=(0.42, 0.90), tot=4, idx=2, pos=(0.5, 0.38))

gravura_piece('2026-12-09_oracao-da-manha_carrossel-04-feed-1080x1350-gravura.png',
    'claeissins_familia_graca.jpg', [
        ('emblem', 0.090), ('gap', 0.020), ('kicker', 'Guarde isso', 21), ('gap', 0.045),
        ('title', 'Salve pra repetir amanhã de manhã.', vk.ESPRESSO, 96, 4), ('gap', 0.030),
        ('italic', 'uma conversa com Deus muda o tom do dia', vk.TERRA, 56, 3),
    ], band=(0.42, 0.90), tot=4, idx=3, pos=(0.5, 0.28))

# ================= QUINTA 10/12 - reflexão =================
gravura_piece('2026-12-10_reflexao_salmos-133-1_feed-1080x1350-gravura.png',
    'jansteen_familia_oracao.jpg', [
        ('emblem', 0.105), ('gap', 0.018), ('kicker', 'Reflexão', 23), ('gap', 0.050),
        ('verse', 'Oh! Quão bom e quão suave é que os irmãos vivam em união!', 92, 4), ('gap', 0.030),
        ('rule', 0.13), ('gap', 0.022), ('ref', 'Salmos 133:1', 27), ('gap', 0.008), ('ref', ARC, 17),
    ], cta='Compartilhe com quem divide o teto com você.', band=(0.20, 0.90), scrim_top=0.16, pos=(0.5, 0.18))

# ================= SEXTA 11/12 - versículo (feed) =================
gravura_piece('2026-12-11_versiculo_efesios-4-32_feed-1080x1350-gravura.png',
    'rembrandt_prodigo.jpg', [
        ('emblem', 0.092), ('gap', 0.016), ('kicker', 'Versículo do dia', 22), ('gap', 0.038),
        ('verse', 'Antes, sede uns para com os outros benignos, misericordiosos, perdoando-vos uns aos outros, como também Deus vos perdoou em Cristo.', 64, 7),
        ('gap', 0.024), ('rule', 0.12), ('gap', 0.020), ('ref', 'Efésios 4:32', 26), ('gap', 0.008), ('ref', ARC, 16),
    ], cta='Salve e volte nesse versículo quando precisar.', band=(0.20, 0.90), scrim_top=0.16, pos=(0.5, 0.18))

# ================= SÁBADO 12/12 - filho pródigo (carrossel 5) =================
gravura_piece('historia_filho-prodigo_carrossel-01-feed-1080x1350-gravura.png',
    'rembrandt_prodigo.jpg', [
        ('emblem', 0.105), ('gap', 0.020), ('kicker', 'História bíblica', 20), ('gap', 0.045),
        ('title', 'Ele esperava cobrança. Encontrou um abraço.', vk.ESPRESSO, 100, 4), ('gap', 0.030),
        ('italic', 'Lucas 15 · o filho pródigo', vk.TERRA, 56, 2),
    ], cta='arraste para o lado', band=(0.42, 0.90), cta_y=0.87, tot=5, idx=0, pos=(0.5, 0.42))

gravura_piece('historia_filho-prodigo_carrossel-02-feed-1080x1350-gravura.png',
    'tissot_prodigo_retorno.jpg', [
        ('kicker', 'Lucas 15:20', 22), ('gap', 0.045),
        ('verse', 'Quando ainda estava longe, viu-o seu pai…', 96, 4), ('gap', 0.030),
        ('rule', 0.12), ('gap', 0.020), ('ref', ARC, 17),
    ], band=(0.45, 0.90), tot=5, idx=1, pos=(0.5, 0.42))

gravura_piece('historia_filho-prodigo_carrossel-03-feed-1080x1350-gravura.png',
    'guercino_prodigo.jpg', [
        ('kicker', 'Lucas 15:20', 22), ('gap', 0.045),
        ('verse', 'E, correndo, lançou-se-lhe ao pescoço, e o beijou.', 96, 4), ('gap', 0.030),
        ('rule', 0.12), ('gap', 0.020), ('ref', ARC, 17),
    ], band=(0.45, 0.90), tot=5, idx=2, pos=(0.5, 0.42))

gravura_piece('historia_filho-prodigo_carrossel-04-feed-1080x1350-gravura.png',
    'tissot_prodigo_partida.jpg', [
        ('emblem', 0.078), ('gap', 0.022), ('kicker', 'Reflexão', 21), ('gap', 0.045),
        ('title', 'Deus não espera você merecer. Ele espera você voltar.', vk.ESPRESSO, 88, 5),
        ('gap', 0.030), ('rule', 0.10),
    ], band=(0.42, 0.90), tot=5, idx=3, pos=(0.5, 0.42))

gravura_piece('historia_filho-prodigo_carrossel-05-feed-1080x1350-gravura.png',
    'rembrandt_prodigo.jpg', [
        ('emblem', 0.088), ('gap', 0.020), ('kicker', 'Guarde isso', 21), ('gap', 0.042),
        ('title', 'Salve pra lembrar: a porta está aberta.', vk.ESPRESSO, 100, 4), ('gap', 0.028),
        ('italic', 'comente “eu voltei” ou envie pra quem precisa ouvir', vk.TERRA, 52, 3),
    ], band=(0.42, 0.90), tot=5, idx=4, pos=(0.5, 0.30), zoom=1.25)

# ================= DOMINGO 13/12 - oração da semana (feed) =================
gravura_piece('oracao-da-semana_filipenses-4-6_feed-1080x1350-gravura.png',
    'durer_maos_oracao.jpg', [
        ('emblem', 0.080), ('gap', 0.014), ('kicker', 'Oração da semana', 22), ('gap', 0.030),
        ('verse', 'Não estejais inquietos por coisa alguma; antes, as vossas petições sejam em tudo conhecidas diante de Deus, pela oração e súplicas, com ação de graças.', 56, 7),
        ('gap', 0.018), ('ref', 'Filipenses 4:6', 25), ('gap', 0.006), ('ref', ARC, 15),
        ('gap', 0.026), ('rule', 0.12), ('gap', 0.024), ('kicker', 'Oração sugerida', 19), ('gap', 0.014),
        ('body', 'Senhor, eu Te entrego os próximos sete dias. Onde eu não consigo, age por mim. Tira de mim a inquietação e enche meu coração de gratidão. Amém.', 32, vk.ESPRESSO, 6),
    ], cta='Vote na enquete dos stories e deixe a sua intenção nos comentários.', band=(0.20, 0.90), cta_y=0.885, cta_size=34, scrim_top=0.16, pos=(0.5, 0.18))

# ================= DOMINGO 13/12 - capa de enquete (story) =================
def gravura_story():
    W, H = 1080, 1920; ss = 2; Wp, Hp = W * ss, H * ss
    im = gravura_bg('millet_angelus.jpg', Wp, Hp, pos=(0.5, 0.40))
    d = ImageDraw.Draw(im)
    stack_dark(im, [
        ('emblem', 0.115), ('gap', 0.022), ('kicker', 'Enquete da semana', 24), ('gap', 0.050),
        ('title', 'Pelo que vamos orar juntos esta semana?', vk.ESPRESSO, 96, 5),
    ], band=(0.16, 0.56), ss=ss)
    y0, y1 = int(Hp * 0.605), int(Hp * 0.825)
    box = [int(Wp * 0.12), y0, int(Wp * 0.88), y1]
    d.rounded_rectangle(box, radius=int(Wp * 0.055), fill=(255, 250, 238), outline=GOLD, width=int(Wp * 0.004))
    f = vk.fit('Nunito-var.ttf', 'SemiBold', 'toque para votar', Wp * 0.55, 36 * ss)
    vk.draw_tracked(d, Wp / 2, y0 + (y1 - y0) * 0.42, 'toque para votar', f, GOLD_D, f.size * 0.12)
    f2 = vk.fit('Nunito-var.ttf', 'SemiBold', 'enquete da semana', Wp * 0.60, 26 * ss)
    vk.draw_tracked(d, Wp / 2, y0 + (y1 - y0) * 0.66, 'enquete da semana', f2, GOLD_D, f2.size * 0.16)
    vk.hairline_frame(im)
    p = vk.finish(im, 'oracao-da-semana_story-enquete-1080x1920-gravura.png', (W, H))
    print('%-62s %5.0f KB' % ('story enquete 1080x1920 -gravura', os.path.getsize(p) / 1024))
    return p

gravura_story()
print('TOTAL gravura PNG:', len([f for f in os.listdir(OUT) if f.endswith('-gravura.png')]))
