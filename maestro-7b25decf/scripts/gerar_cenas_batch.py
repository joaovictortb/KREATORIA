# -*- coding: utf-8 -*-
"""Gera TODAS as cenas dos Reels num unico processo (carrega o SDXL uma vez so).

Evita o crash (0xC0000005) de abrir/fechar o modelo a cada imagem no Windows.
Uso: python gerar_cenas_batch.py [--force]
"""
import json, os, sys, time
import torch
from diffusers import StableDiffusionXLPipeline

MODEL = r"D:\models\sd_xl_base_1.0.safetensors"
HOME = os.environ["USERPROFILE"]
SCR = os.path.join(HOME, "agentes", "os-xilas", "shared", "imagens", "scripts")
OUT = os.path.join(HOME, "agentes", "os-xilas", "shared", "imagens", "sdxl", "cenas")
SPEC = os.path.join(SCR, "cenas_reels_sdxl.json")

NEGATIVO = ("cartoon, anime, illustration, painting, low quality, blurry, jpeg artifacts, watermark, "
            "text, letters, logo, deformed hands, extra fingers, distorted face, modern clothes, "
            "modern objects, neon colors, oversaturated, plastic skin, 3d render")

force = "--force" in sys.argv
cenas = json.load(open(SPEC, encoding="utf-8"))
faltam = [c for c in cenas if force or not os.path.exists(os.path.join(OUT, c["id"] + ".png"))]
print("a gerar:", [c["id"] for c in faltam], flush=True)
if not faltam:
    sys.exit(0)

pipe = StableDiffusionXLPipeline.from_single_file(
    MODEL, torch_dtype=torch.float16, use_safetensors=True, add_watermarker=False)
pipe.enable_attention_slicing()
pipe.vae.enable_slicing()
pipe.vae.enable_tiling()
pipe.enable_model_cpu_offload()
print("[i] modelo carregado", flush=True)

for c in faltam:
    t0 = time.time()
    img = pipe(prompt=c["prompt"], negative_prompt=NEGATIVO, width=832, height=1216,
               num_inference_steps=30, guidance_scale=5.5,
               generator=torch.Generator("cpu").manual_seed(7)).images[0]
    dst = os.path.join(OUT, c["id"] + ".png")
    img.save(dst)
    print("%s ok %.1fs" % (c["id"], time.time() - t0), flush=True)
print("FIM", len([f for f in os.listdir(OUT) if f.endswith(".png")]), flush=True)
