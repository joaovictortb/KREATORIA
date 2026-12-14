"""Capa (banner) do canal no YouTube: 2560x1440, texto só na área segura (1546x423 central).

Uso:
    python -m estudio.capa_youtube            # gera fundos (GPU, espera a placa) e compõe
    python -m estudio.capa_youtube --so-texto # recompõe só o texto

Saída: posts/capa_youtube/capa_<ideia>_c<k>.png + previa_<...>.png (como aparece no celular/PC).
"""
import argparse, os, sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .gpu import trava_gpu
from .imagens import MODELOS

W, H = 2560, 1440
SAFE_W, SAFE_H = 1546, 423
GW, GH = 1344, 768   # 16:9 nativo do SDXL
PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "posts", "capa_youtube")
FONTES = r"D:\agentes\os-xilas\shared\imagens\fontes"
CANDIDATOS = 2
ESTILO = (", painterly watercolor and soft oil illustration, warm golden hour light, cinematic, wide panoramic, "
          "rich but gentle colors, high quality, calm open space in the center")
NEG = "text, letters, words, watermark, logo, face of jesus, ugly, deformed hands, extra fingers, photo, 3d render, dark, horror"
IDEIAS = {
    "a_caminho": ("a peaceful country road through golden wheat fields and green rolling hills at sunset, "
                  "a small family of distant silhouettes walking together hand in hand, soft rays of light from the sky", 5101),
    "b_biblia": ("an old open bible on a rustic wooden table, weathered hands of an elderly person resting on the pages, "
                 "warm golden light rays coming through a window, soft bokeh, cozy", 5202),
}


def fonte(nome, tam, peso=None):
    f = ImageFont.truetype(os.path.join(FONTES, nome), tam)
    if peso:
        try:
            f.set_variation_by_name(peso)
        except (OSError, ValueError):
            pass
    return f


def compor(fundo):
    img = fundo.convert("RGB").resize((W, H), Image.LANCZOS)
    # escurece suave a faixa central para o título creme ler bem
    veu = Image.new("L", (W, H), 0)
    ImageDraw.Draw(veu).rectangle([(W - SAFE_W) // 2 - 120, (H - SAFE_H) // 2 - 40,
                                   (W + SAFE_W) // 2 + 120, (H + SAFE_H) // 2 + 40], fill=120)
    img = Image.composite(Image.new("RGB", (W, H), (40, 22, 12)), img, veu.filter(ImageFilter.GaussianBlur(120)))

    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds, d = ImageDraw.Draw(sombra), ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2
    titulo, sub, rod = "Reencontro em Família", "Histórias da Bíblia, versículos e orações", "NOVOS VÍDEOS TODA SEMANA"
    ft = fonte("PlayfairDisplay-var.ttf", 150, "Bold")
    fs = fonte("PlayfairDisplay-Italic-var.ttf", 58, "Italic")
    fr = fonte("Nunito-var.ttf", 38, "Bold")
    linhas = [(titulo, ft, (255, 244, 222), cy - 70), (sub, fs, (255, 236, 205), cy + 60), (rod, fr, (240, 196, 120), cy + 150)]
    for t, f, _, y in linhas:
        ds.text((cx + 4, y + 6), t, font=f, fill=(0, 0, 0, 170), anchor="mm")
    img.paste(Image.alpha_composite(img.convert("RGBA"), sombra.filter(ImageFilter.GaussianBlur(10))).convert("RGB"))
    d = ImageDraw.Draw(img)
    for t, f, cor, y in linhas:
        d.text((cx, y), t, font=f, fill=cor, anchor="mm")
    d.line([(cx - 260, cy + 12), (cx + 260, cy + 12)], fill=(232, 190, 110), width=4)   # filete dourado
    return img


def previa(capa):
    """Mostra o recorte do celular (área segura) e do PC (2560x423) lado a lado."""
    cel = capa.crop(((W - SAFE_W) // 2, (H - SAFE_H) // 2, (W + SAFE_W) // 2, (H + SAFE_H) // 2)).resize((1280, 350))
    pc = capa.crop((0, (H - SAFE_H) // 2, W, (H + SAFE_H) // 2)).resize((1280, 211))
    tv = capa.resize((1280, 720))
    out = Image.new("RGB", (1280, 720 + 350 + 211 + 60), (30, 30, 30))
    d = ImageDraw.Draw(out)
    f = fonte("Nunito-var.ttf", 18, "Bold")
    y = 0
    for nome, im in (("TV (inteira)", tv), ("Computador", pc), ("Celular", cel)):
        out.paste(im, (0, y)); d.text((8, y + 4), nome, font=f, fill=(255, 255, 0)); y += im.height + 20
    return out


def gerar_fundos():
    faltam = [(n, k) for n in IDEIAS for k in range(1, CANDIDATOS + 1)
              if not os.path.exists(os.path.join(PASTA, "fundos", f"{n}_c{k}.png"))]
    if not faltam:
        return
    with trava_gpu(f"capa youtube ({len(faltam)})"):
        import torch
        from diffusers import StableDiffusionXLPipeline
        pipe = StableDiffusionXLPipeline.from_single_file(MODELOS["juggernaut_xl_v9"], torch_dtype=torch.float16,
                                                          use_safetensors=True)
        pipe.enable_model_cpu_offload()
        pipe.vae.enable_tiling()
        pipe.set_progress_bar_config(disable=True)
        for n, k in faltam:
            cena, seed = IDEIAS[n]
            g = torch.Generator("cpu").manual_seed(seed + (k - 1) * 7919)
            pipe(cena + ESTILO, negative_prompt=NEG, width=GW, height=GH, num_inference_steps=34,
                 guidance_scale=6.0, generator=g).images[0].save(os.path.join(PASTA, "fundos", f"{n}_c{k}.png"))
            print(f"fundo pronto: {n} c{k}", flush=True)
        del pipe
        torch.cuda.empty_cache()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--so-texto", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(os.path.join(PASTA, "fundos"), exist_ok=True)
    if not a.so_texto:
        gerar_fundos()
    for n in IDEIAS:
        for k in range(1, CANDIDATOS + 1):
            arq = os.path.join(PASTA, "fundos", f"{n}_c{k}.png")
            if os.path.exists(arq):
                capa = compor(Image.open(arq))
                capa.save(os.path.join(PASTA, f"capa_{n}_c{k}.png"))
                previa(capa).save(os.path.join(PASTA, f"previa_{n}_c{k}.jpg"), quality=88)
    print(f"pronto: {PASTA}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
