"""Posts de imagem estilo "frase de fé" (aquarela + frase grande + Amém + versículo ARC).

Uso:
    python -m estudio.posts_imagem posts/lote_01.json            # gera fundos (GPU) e compõe
    python -m estudio.posts_imagem posts/lote_01.json --so-texto # recompõe só o texto (sem GPU)

Saída: posts/<lote>/<id>_c<k>.png (1080x1350, 4:5) + fundos em posts/<lote>/fundos/.
O fundo é gerado pelo SDXL sem texto; o texto é desenhado com PIL (o SDXL erra letras).
Regras: sem promessa de cura/milagre/dinheiro, sem rosto de Jesus, versículo ARC exato.
"""
import argparse, json, os, sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .gpu import trava_gpu
from .imagens import MODELOS

W, H = 1080, 1350
GW, GH = 1024, 896          # fundo largo: fica no alto da arte, texto embaixo (como o exemplo)
CANDIDATOS = 2
FONTE = r"D:\agentes\os-xilas\shared\imagens\fontes\Nunito-var.ttf"
CORES = {"n": (24, 66, 52), "d": (184, 92, 26), "a": (24, 66, 52)}
CREME = (253, 246, 232)
NEG = ("palm tree, text, letters, words, watermark, signature, logo, face of jesus, ugly, deformed hands, extra fingers, "
       "photo, 3d render, dark, gloomy, horror")
ESTILO = (", delicate watercolor on textured paper, soft pastel colors, airy, centered composition, "
          "high quality illustration")


def fonte(tam, peso="Black"):
    f = ImageFont.truetype(FONTE, tam)
    try:
        f.set_variation_by_name(peso)
    except (OSError, ValueError):
        pass
    return f


def caber(texto, tam, largura, peso="Black"):
    """Maior fonte (até tam) em que o texto cabe na largura."""
    while tam > 20:
        f = fonte(tam, peso)
        if ImageDraw.Draw(Image.new("L", (1, 1))).textlength(texto, font=f) <= largura:
            return f
        tam -= 4
    return fonte(tam, peso)


def compor(fundo, post):
    ih = round(W * fundo.height / fundo.width)
    img = Image.new("RGB", (W, H), CREME)
    img.paste(fundo.convert("RGB").resize((W, ih), Image.LANCZOS), (0, 0))
    # véu creme na metade de baixo: texto legível sem perder a textura da aquarela
    veu = Image.new("L", (W, H), 0)
    dv = ImageDraw.Draw(veu)
    ini, fim = int(H * 0.46), ih - 12   # some aos poucos até o fim do desenho: sem borda reta
    for y in range(ini, H):
        dv.line([(0, y), (W, y)], fill=int(255 * min(1, (y - ini) / (fim - ini)) ** 1.6))
    img = Image.composite(Image.new("RGB", (W, H), CREME), img, veu.filter(ImageFilter.GaussianBlur(8)))

    d = ImageDraw.Draw(img)
    tam = {"n": 92, "d": 170, "a": 96}
    # linhas pela linha de base: espaçamento igual, acento não empurra nem encosta
    y = int(H * 0.53)
    for i, (texto, est) in enumerate(post["linhas"]):
        f = caber(texto, tam[est], W - 120)
        y += int(f.size * (0.80 if i == 0 else 1.02))
        d.text((W / 2, y), texto, font=f, fill=CORES[est], anchor="ms",
               stroke_width=6, stroke_fill=(255, 252, 244))

    # rodapé fixo, de baixo para cima: @ / referência / versículo
    d.text((W / 2, H - 24), "@reencontroemfamilia", font=fonte(24, "SemiBold"), fill=(150, 140, 120), anchor="mb")
    d.text((W / 2, H - 66), post["referencia"], font=fonte(30, "Bold"), fill=(120, 90, 50), anchor="mb")
    fv = caber(post["versiculo"], 38, W - 140, "SemiBold")
    d.text((W / 2, H - 110), post["versiculo"], font=fv, fill=(60, 60, 50), anchor="mb")
    return img


def gerar_fundos(posts, pasta):
    faltam = [(p, k) for p in posts for k in range(1, CANDIDATOS + 1)
              if not os.path.exists(os.path.join(pasta, f"{p['id']}_c{k}.png"))]
    if not faltam:
        return
    with trava_gpu(f"posts de imagem ({len(faltam)})"):
        import torch
        from diffusers import StableDiffusionXLPipeline
        pipe = StableDiffusionXLPipeline.from_single_file(MODELOS["juggernaut_xl_v9"], torch_dtype=torch.float16,
                                                          use_safetensors=True)
        pipe.enable_model_cpu_offload()
        pipe.vae.enable_tiling()
        pipe.set_progress_bar_config(disable=True)
        for p, k in faltam:
            g = torch.Generator("cpu").manual_seed(p.get("seed", 4000) + (k - 1) * 7919)
            img = pipe(p["cena"] + ESTILO, negative_prompt=NEG, width=GW, height=GH,
                       num_inference_steps=32, guidance_scale=6.0, generator=g).images[0]
            img.save(os.path.join(pasta, f"{p['id']}_c{k}.png"))
            print(f"fundo pronto: {p['id']} c{k}", flush=True)
        del pipe
        torch.cuda.empty_cache()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("lote")
    ap.add_argument("--so-texto", action="store_true")
    a = ap.parse_args(argv)
    cfg = json.load(open(a.lote, encoding="utf-8"))
    saida = os.path.join(os.path.dirname(os.path.abspath(a.lote)), cfg["lote"])
    fundos = os.path.join(saida, "fundos")
    os.makedirs(fundos, exist_ok=True)
    if not a.so_texto:
        gerar_fundos(cfg["posts"], fundos)
    for p in cfg["posts"]:
        for k in range(1, CANDIDATOS + 1):
            arq = os.path.join(fundos, f"{p['id']}_c{k}.png")
            if os.path.exists(arq):
                compor(Image.open(arq), p).save(os.path.join(saida, f"{p['id']}_c{k}.png"), quality=95)
        with open(os.path.join(saida, f"{p['id']}_legenda.txt"), "w", encoding="utf-8") as fh:
            fh.write(p["legenda"])
    print(f"pronto: {saida}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
