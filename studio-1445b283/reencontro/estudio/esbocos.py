"""Esboços de composição para cenas que o SDXL não monta só com texto.

O modelo pinta por cima do esboço (img2img, força ~0,9): a composição fica garantida e a pintura continua livre.
Uso em cenas_pN.json: "guia": {"tipo": "corredor_agua", "pessoas": 7, "forca": 0.9}
Testado em 10/12/2026: "mar aberto com muros de água" só saiu certo com o esboço; com texto puro virava
litoral, cânion de pedra ou parede de tijolo.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _textura(img, seed=1, ruido=22, desfoque=3):
    """Ruído leve: dá liberdade para o modelo pintar textura (água, areia) sem perder a composição."""
    a = np.asarray(img).astype(np.float32) + np.random.default_rng(seed).normal(0, ruido, (img.height, img.width, 3))
    return Image.fromarray(a.clip(0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(desfoque))


def corredor_agua(w, h, pessoas=7, horizonte=0.42, altura_muro=0.16, perto=False):
    """Caminho de areia entre dois muros de água em perspectiva, céu de amanhecer no fundo.
    perto=True: pessoas maiores, em primeiro plano (o povo atravessando)."""
    g = Image.new("RGB", (w, h), (240, 205, 150)); d = ImageDraw.Draw(g)
    vx, vy = w // 2, int(h * horizonte)
    d.rectangle([0, 0, w, vy], fill=(250, 220, 160))
    topo = int(h * altura_muro)
    d.polygon([(0, topo), (vx - 28, vy - 60), (vx - 22, vy + 6), (w * 0.28, h), (0, h)], fill=(30, 110, 125))
    d.polygon([(w, topo), (vx + 28, vy - 60), (vx + 22, vy + 6), (w * 0.72, h), (w, h)], fill=(30, 115, 130))
    d.polygon([(vx - 22, vy + 6), (vx + 22, vy + 6), (w * 0.72, h), (w * 0.28, h)], fill=(205, 175, 125))
    for i in range(pessoas):
        if perto:   # grupo caminhando no meio do caminho, de costas
            x = vx + (i - pessoas / 2) * 34; y = int(h * 0.68) + (i % 3) * 18; r = 16
        else:
            x = vx + (i - pessoas / 2) * 12; y = vy + 90 + (i % 2) * 6; r = 4
        d.ellipse([x - r, y - r * 2.7, x + r, y + r * 2.7], fill=(60, 45, 35))
    return _textura(g)


TIPOS = {"corredor_agua": corredor_agua}


def esboco(guia, w, h):
    params = {k: v for k, v in guia.items() if k not in ("tipo", "forca")}
    return TIPOS[guia["tipo"]](w, h, **params)
