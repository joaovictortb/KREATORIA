"""Post de imagem (aquarela + frase de fé grande + "Amém!") para a Página do Facebook.
Uso: python gerar_post.py <pasta_saida> "<linha grande>" "<linha menor>" "<prompt da arte>" [seed]
Arte: SDXL local (Juggernaut) sem texto; o texto entra por PIL (ortografia garantida).
Respeita a trava da GPU do estúdio."""
import os, sys
sys.path.insert(0, r"D:\agentes\os-xilas\studio-1445b283\reencontro")
from estudio.gpu import trava_gpu
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MODELO = "D:/models/juggernaut_xl_v9.safetensors"
ESTILO = ("soft watercolor painting, gentle pastel colors, paper texture, light washes, dreamy, "
          "large empty soft sky area in the lower half for text, ")
NEG = "text, letters, words, watermark, logo, signature, dark, gloomy, horror, deformed hands, extra fingers, photo"
W, H = 896, 1120   # 4:5
FONTES = r"C:\Windows\Fonts"


def arte(prompt, seed, destino):
    with trava_gpu("post de imagem"):
        import torch
        from diffusers import StableDiffusionXLPipeline
        pipe = StableDiffusionXLPipeline.from_single_file(MODELO, torch_dtype=torch.float16, use_safetensors=True)
        pipe.enable_model_cpu_offload(); pipe.vae.enable_tiling(); pipe.set_progress_bar_config(disable=True)
        img = pipe(prompt=ESTILO + prompt, negative_prompt=NEG, width=W, height=H, num_inference_steps=36,
                   guidance_scale=6.0, generator=torch.Generator("cpu").manual_seed(seed)).images[0]
        img.save(destino)
        del pipe; torch.cuda.empty_cache()


def quebrar(d, texto, fonte, largura):
    linhas, atual = [], ""
    for p in texto.split():
        t = (atual + " " + p).strip()
        if d.textlength(t, font=fonte) <= largura:
            atual = t
        else:
            linhas.append(atual); atual = p
    return linhas + [atual]


def texto(base, grande, menor, destino):
    im = Image.open(base).convert("RGB").resize((1080, 1350), Image.LANCZOS)
    # véu claro na metade de baixo: letra escura sempre legível sobre a aquarela
    veu = Image.new("L", im.size, 0); dv = ImageDraw.Draw(veu)
    for y in range(im.height):
        dv.line([(0, y), (im.width, y)], fill=int(205 * min(1, max(0, (y - 560) / 260))))
    im = Image.composite(Image.new("RGB", im.size, (253, 247, 236)), im, veu.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(im)
    escuro, dourado = (28, 52, 46), (176, 96, 30)
    f1 = ImageFont.truetype(os.path.join(FONTES, "seguibl.ttf"), 92)
    f2 = ImageFont.truetype(os.path.join(FONTES, "seguibl.ttf"), 64)
    f3 = ImageFont.truetype(os.path.join(FONTES, "seguibl.ttf"), 120)
    y = 760
    for l in quebrar(d, grande, f1, 940):
        d.text((540, y), l, font=f1, fill=escuro, anchor="mt"); y += 104
    y += 10
    for l in quebrar(d, menor, f2, 940):
        d.text((540, y), l, font=f2, fill=dourado, anchor="mt"); y += 76
    d.text((540, max(y + 20, 1190)), "Amém!", font=f3, fill=escuro, anchor="mt")
    f4 = ImageFont.truetype(os.path.join(FONTES, "segoeuib.ttf"), 26)
    d.text((1050, 1330), "@reencontroemfamilia", font=f4, fill=(90, 90, 90), anchor="rb")
    im.save(destino, quality=93)


if __name__ == "__main__":
    pasta, grande, menor, prompt = sys.argv[1:5]
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 77
    os.makedirs(pasta, exist_ok=True)
    base = os.path.join(pasta, "arte.png")
    if not os.path.exists(base):
        arte(prompt, seed, base)
    texto(base, grande, menor, os.path.join(pasta, "post.jpg"))
    print("post pronto:", os.path.join(pasta, "post.jpg"), flush=True)
