# -*- coding: utf-8 -*-
"""Regera as cenas com Jonas (SDXL + IP-Adapter Plus Face, uma so referencia), vertical e horizontal, seed fixa.
Uso: python gen_ipa.py N  -> pN/img/cenaXX_v9_{v,h}.png"""
import os, sys, time
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ.setdefault('HF_HUB_CACHE', r'D:\caches\hf\hub')
os.environ['HF_HOME'] = os.environ.get('HF_HOME', r'D:\caches\hf').strip('"')  # variável do Windows veio com aspas
import torch
from diffusers import StableDiffusionXLPipeline
from diffusers.utils import load_image
HERE = r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas"
sys.path.insert(0, HERE)
from parse_parte import parse
N = int(sys.argv[1])
OUT = os.path.join(HERE, f"p{N}", "img"); os.makedirs(OUT, exist_ok=True)
REF = load_image(os.path.join(HERE, 'ref', 'jonas_referencia.png'))
FICHA = ("Jonas, a Hebrew man in his forties, short brown hair, short stubble beard, beige linen tunic, "
         "dark brown cloak, leather belt, tired expression, ")
STYLE = "painted biblical illustration, oil painting, golden warm light, detailed, "
NEG = ("deformed, extra limbs, missing legs, extra fingers, fused fingers, bad hands, crooked eyes, asymmetric face, "
       "blurry, lowres, text, watermark, logo, cartoon, anime, Jesus, modern clothes, extra people, coins, gold coins")
FMT = {"v": (832, 1216), "h": (1216, 832)}
pipe = StableDiffusionXLPipeline.from_single_file("D:/models/sd_xl_base_1.0.safetensors", torch_dtype=torch.float16, use_safetensors=True)
pipe.load_ip_adapter(r"D:\models\ip-adapter", subfolder="sdxl_models", weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors", image_encoder_folder="models/image_encoder")
pipe.set_ip_adapter_scale([0.6])
pipe.enable_model_cpu_offload()
# sem attention_slicing: ele troca os processadores do IP-Adapter (erro tuple .shape)
for c in parse(N):
    if "Jonas" not in c["pers"]:
        continue
    prompt = STYLE + FICHA + c["desc"]
    for f, (w, h) in FMT.items():
        path = os.path.join(OUT, f"cena{c['n']:02d}_v9_{f}.png")
        if os.path.exists(path):
            continue
        t = time.time()
        img = pipe(prompt=prompt, negative_prompt=NEG, width=w, height=h, num_inference_steps=32,
                   guidance_scale=6.5, ip_adapter_image=[REF],
                   generator=torch.Generator("cpu").manual_seed(424242)).images[0]
        img.save(path)
        print("cena", c['n'], f, round(time.time() - t), "s", flush=True)
print("ok", flush=True)
