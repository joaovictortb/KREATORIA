# -*- coding: utf-8 -*-
"""Imagens por cena com SDXL local (2 variações por cena, vertical e horizontal).
Uso: python gen_imgs.py N  -> pN/img/cenaXX_v{1,2}_{v,h}.png (salta os que já existem)"""
import os, sys, time
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ.setdefault('HF_HUB_CACHE', r'D:\caches\hf\hub')
import torch
from diffusers import StableDiffusionXLPipeline
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from parse_parte import parse
N = int(sys.argv[1])
OUT = os.path.join(HERE, f"p{N}", "img"); os.makedirs(OUT, exist_ok=True)
FICHA = ("Jonas, a Hebrew man in his forties, short brown hair, short stubble beard, beige linen tunic, "
         "dark brown cloak, leather belt, tired expression, ")
STYLE = "painted biblical illustration, oil painting, golden warm light, detailed, "
NEG = ("deformed, extra limbs, missing legs, extra fingers, fused fingers, bad hands, crooked eyes, asymmetric face, "
       "blurry, lowres, text, watermark, logo, cartoon, anime, Jesus, modern clothes, extra people")
FMT = {"v": (832, 1216), "h": (1216, 832)}
pipe = StableDiffusionXLPipeline.from_single_file("D:/models/sd_xl_base_1.0.safetensors", torch_dtype=torch.float16, use_safetensors=True)
pipe.enable_model_cpu_offload()
for c in parse(N):
    pers = FICHA if "Jonas" in c["pers"] else ""
    prompt = STYLE + pers + c["desc"]
    for var in (1, 2):
        for f, (w, h) in FMT.items():
            path = os.path.join(OUT, f"cena{c['n']:02d}_v{var}_{f}.png")
            if os.path.exists(path):
                continue
            t = time.time()
            img = pipe(prompt=prompt, negative_prompt=NEG, width=w, height=h, num_inference_steps=30,
                       guidance_scale=6.5, generator=torch.Generator("cpu").manual_seed(c["n"] * 100 + var)).images[0]
            img.save(path)
            print("cena", c["n"], var, f, round(time.time() - t), "s", flush=True)
print("ok")
