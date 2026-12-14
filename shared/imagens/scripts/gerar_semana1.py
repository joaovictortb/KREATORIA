# -*- coding: utf-8 -*-
"""Semana 1 (07-13/12/2026) - peças estáticas do @reencontroemfamilia.
Textos do @roteirista (task #14). Identidade: shared/imagens/guia-visual.md.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visual_kit as vk
from PIL import Image, ImageDraw

ARC = 'Almeida Revista e Corrigida (ARC)'


def dots(im, idx, total):
    W, H = im.size
    d = ImageDraw.Draw(im)
    r = int(W * 0.0065); gap = int(W * 0.028)
    y = int(H * 0.918) if H < W * 1.5 else int(H * 0.905)
    for i in range(total):
        cx = W / 2 - (total - 1) * gap / 2 + i * gap
        d.ellipse([cx - r, y - r, cx + r, y + r],
                  fill=(vk.GOLD_D if i == idx else (219, 202, 178)))


def piece(name, items, cta=None, band=(0.15, 0.79), glow=(0.5, 0.44), rays=True,
          size=(1080, 1350), ss=2, cta_y=0.845, idx=None, tot=None):
    W, H = size; Wp, Hp = W * ss, H * ss
    im = vk.base_canvas(Wp, Hp, glow=glow)
    if rays:
        vk.celestial_rays(im, Wp * 0.5, Hp * 0.46, Wp * 0.30, Wp * 0.62, 9)
    top, total = vk.stack(im, items, band=band, ss=ss)
    d = ImageDraw.Draw(im)
    if cta:
        f, ls = vk.fit_wrap('Nunito-var.ttf', 'SemiBold', cta, Wp * 0.78, 38 * ss, 2, 28 * ss)
        vk.draw_lines(d, Wp / 2, Hp * cta_y, ls, f, vk.TERRA, f.size * 1.32)
    vk.hairline_frame(im)
    im = im.resize((W, H), Image.LANCZOS).convert('RGB')
    if tot:
        dots(im, idx, tot)
    p = os.path.join(vk.OUT, name)
    im.save(p, 'PNG', optimize=True)
    bandh = (band[1] - band[0]) * Hp
    flag = 'ok' if total <= bandh else 'ESTOUROU %.0f' % ((total - bandh) / ss)
    print('%-56s h=%4.0f/%4.0f %s %5.0f KB' % (name, total / ss, bandh / ss, flag, os.path.getsize(p) / 1024))
    return p


# ================= SEGUNDA 07/12 - versículo do dia =================
piece('2026-12-07_versiculo_josue-24-15_feed-1080x1350.png', [
    ('emblem', 0.105),
    ('gap', 0.018),
    ('kicker', 'Versículo do dia', 23),
    ('gap', 0.055),
    ('verse', 'Eu e a minha casa serviremos ao Senhor.', 112, 3),
    ('gap', 0.030),
    ('rule', 0.13),
    ('gap', 0.022),
    ('ref', 'Josué 24:15', 27),
    ('gap', 0.008),
    ('ref', ARC, 17),
], cta='Salve e compartilhe com alguém da sua casa.')

# ================= QUARTA 09/12 - oração da manhã (carrossel 4) =================
piece('2026-12-09_oracao-da-manha_carrossel-01-feed-1080x1350.png', [
    ('emblem', 0.115),
    ('gap', 0.022),
    ('kicker', 'Quarta 09/12', 22),
    ('gap', 0.045),
    ('title', 'Oração da manhã', vk.ESPRESSO, 118, 2),
    ('gap', 0.030),
    ('italic', 'comece o dia falando com Deus antes de falar com o mundo', vk.TERRA, 58, 3),
    ('gap', 0.035),
    ('rule', 0.11),
], cta='arraste para o lado', band=(0.17, 0.79), tot=4, idx=0)

piece('2026-12-09_oracao-da-manha_carrossel-02-feed-1080x1350.png', [
    ('kicker', 'Palavra da manhã', 22),
    ('gap', 0.045),
    ('verse', 'Pela manhã, ouvirás a minha voz, ó Senhor…', 96, 4),
    ('gap', 0.030),
    ('rule', 0.12),
    ('gap', 0.022),
    ('ref', 'Salmos 5:3', 27),
    ('gap', 0.008),
    ('ref', ARC, 17),
], band=(0.22, 0.79), tot=4, idx=1)

piece('2026-12-09_oracao-da-manha_carrossel-03-feed-1080x1350.png', [
    ('emblem', 0.080),
    ('gap', 0.020),
    ('kicker', 'Oração sugerida', 21),
    ('gap', 0.040),
    ('italic', 'Pai, entrego a Ti este dia. Vai à frente de cada passo, guarda a minha casa e enche o meu coração de paz. Amém.', vk.ESPRESSO, 78, 8),
    ('gap', 0.030),
    ('rule', 0.10),
], band=(0.20, 0.80), tot=4, idx=2)

piece('2026-12-09_oracao-da-manha_carrossel-04-feed-1080x1350.png', [
    ('emblem', 0.090),
    ('gap', 0.020),
    ('kicker', 'Guarde isso', 21),
    ('gap', 0.045),
    ('title', 'Salve pra repetir amanhã de manhã.', vk.ESPRESSO, 96, 4),
    ('gap', 0.030),
    ('italic', 'uma conversa com Deus muda o tom do dia', vk.TERRA, 56, 3),
], band=(0.19, 0.80), tot=4, idx=3)

# ================= QUINTA 10/12 - reflexão =================
piece('2026-12-10_reflexao_salmos-133-1_feed-1080x1350.png', [
    ('emblem', 0.105),
    ('gap', 0.018),
    ('kicker', 'Reflexão', 23),
    ('gap', 0.050),
    ('verse', 'Oh! Quão bom e quão suave é que os irmãos vivam em união!', 92, 4),
    ('gap', 0.030),
    ('rule', 0.13),
    ('gap', 0.022),
    ('ref', 'Salmos 133:1', 27),
    ('gap', 0.008),
    ('ref', ARC, 17),
], cta='Compartilhe com quem divide o teto com você.')

# ================= SEXTA 11/12 - versículo (feed) =================
piece('2026-12-11_versiculo_efesios-4-32_feed-1080x1350.png', [
    ('emblem', 0.092),
    ('gap', 0.016),
    ('kicker', 'Versículo do dia', 22),
    ('gap', 0.038),
    ('verse', 'Antes, sede uns para com os outros benignos, misericordiosos, perdoando-vos uns aos outros, como também Deus vos perdoou em Cristo.', 64, 7),
    ('gap', 0.024),
    ('rule', 0.12),
    ('gap', 0.020),
    ('ref', 'Efésios 4:32', 26),
    ('gap', 0.008),
    ('ref', ARC, 16),
], cta='Salve e volte nesse versículo quando precisar.', band=(0.13, 0.80))

# ================= SÁBADO 12/12 - filho pródigo (carrossel 5) =================
piece('historia_filho-prodigo_carrossel-01-feed-1080x1350.png', [
    ('emblem', 0.105),
    ('gap', 0.020),
    ('kicker', 'História bíblica', 20),
    ('gap', 0.045),
    ('title', 'Ele esperava cobrança. Encontrou um abraço.', vk.ESPRESSO, 100, 4),
    ('gap', 0.030),
    ('italic', 'Lucas 15 · o filho pródigo', vk.TERRA, 56, 2),
], cta='arraste para o lado', band=(0.17, 0.79), tot=5, idx=0)

piece('historia_filho-prodigo_carrossel-02-feed-1080x1350.png', [
    ('kicker', 'Lucas 15:20', 22),
    ('gap', 0.045),
    ('verse', 'Quando ainda estava longe, viu-o seu pai…', 96, 4),
    ('gap', 0.030),
    ('rule', 0.12),
    ('gap', 0.020),
    ('ref', ARC, 17),
], band=(0.22, 0.79), tot=5, idx=1)

piece('historia_filho-prodigo_carrossel-03-feed-1080x1350.png', [
    ('kicker', 'Lucas 15:20', 22),
    ('gap', 0.045),
    ('verse', 'E, correndo, lançou-se-lhe ao pescoço, e o beijou.', 96, 4),
    ('gap', 0.030),
    ('rule', 0.12),
    ('gap', 0.020),
    ('ref', ARC, 17),
], band=(0.22, 0.79), tot=5, idx=2)

piece('historia_filho-prodigo_carrossel-04-feed-1080x1350.png', [
    ('emblem', 0.078),
    ('gap', 0.022),
    ('kicker', 'Reflexão', 21),
    ('gap', 0.045),
    ('title', 'Deus não espera você merecer. Ele espera você voltar.', vk.ESPRESSO, 88, 5),
    ('gap', 0.030),
    ('rule', 0.10),
], band=(0.18, 0.80), tot=5, idx=3)

piece('historia_filho-prodigo_carrossel-05-feed-1080x1350.png', [
    ('emblem', 0.088),
    ('gap', 0.020),
    ('kicker', 'Guarde isso', 21),
    ('gap', 0.042),
    ('title', 'Salve pra lembrar: a porta está aberta.', vk.ESPRESSO, 100, 4),
    ('gap', 0.028),
    ('italic', 'comente “eu voltei” ou envie pra quem precisa ouvir', vk.TERRA, 52, 3),
], band=(0.19, 0.79), tot=5, idx=4)

# ================= DOMINGO 13/12 - oração da semana (feed) =================
piece('oracao-da-semana_filipenses-4-6_feed-1080x1350.png', [
    ('emblem', 0.080),
    ('gap', 0.014),
    ('kicker', 'Oração da semana', 22),
    ('gap', 0.030),
    ('verse', 'Não estejais inquietos por coisa alguma; antes, as vossas petições sejam em tudo conhecidas diante de Deus, pela oração e súplicas, com ação de graças.', 56, 7),
    ('gap', 0.018),
    ('ref', 'Filipenses 4:6', 25),
    ('gap', 0.006),
    ('ref', ARC, 15),
    ('gap', 0.026),
    ('rule', 0.12),
    ('gap', 0.024),
    ('kicker', 'Oração sugerida', 19),
    ('gap', 0.014),
    ('body', 'Senhor, eu Te entrego os próximos sete dias. Onde eu não consigo, age por mim. Tira de mim a inquietação e enche meu coração de gratidão. Amém.', 32, vk.ESPRESSO, 6),
], cta='Vote na enquete dos stories e deixe a sua intenção nos comentários.', band=(0.11, 0.80), cta_y=0.855)

# ================= DOMINGO 13/12 - capa de enquete (story) =================
W, H = 1080, 1920; ss = 2; Wp, Hp = W * ss, H * ss
im = vk.base_canvas(Wp, Hp, glow=(0.5, 0.40), glow_r=0.85)
vk.celestial_rays(im, Wp * 0.5, Hp * 0.40, Wp * 0.34, Wp * 0.78, 11)
d = ImageDraw.Draw(im)
vk.stack(im, [
    ('emblem', 0.115),
    ('gap', 0.022),
    ('kicker', 'Enquete da semana', 24),
    ('gap', 0.050),
    ('title', 'Pelo que vamos orar juntos esta semana?', vk.ESPRESSO, 96, 5),
], band=(0.15, 0.60), ss=ss)
y0, y1 = int(Hp * 0.605), int(Hp * 0.825)
box = [int(Wp * 0.12), y0, int(Wp * 0.88), y1]
d.rounded_rectangle(box, radius=int(Wp * 0.055), fill=(255, 250, 238), outline=vk.GOLD, width=int(Wp * 0.004))
f = vk.fit('Nunito-var.ttf', 'SemiBold', 'toque para votar', Wp * 0.55, 36 * ss)
vk.draw_tracked(d, Wp / 2, y0 + (y1 - y0) * 0.42, 'toque para votar', f, vk.GOLD_D, f.size * 0.12)
f2 = vk.fit('Nunito-var.ttf', 'SemiBold', 'enquete da semana', Wp * 0.60, 26 * ss)
vk.draw_tracked(d, Wp / 2, y0 + (y1 - y0) * 0.66, 'enquete da semana', f2, vk.GOLD_D, f2.size * 0.16)
vk.hairline_frame(im)
p = vk.finish(im, 'oracao-da-semana_story-enquete-1080x1920.png', (W, H))
print('%-56s %5.0f KB' % ('story enquete 1080x1920', os.path.getsize(p) / 1024))
print('TOTAL PNG:', len([f for f in os.listdir(vk.OUT) if f.endswith('.png')]))
