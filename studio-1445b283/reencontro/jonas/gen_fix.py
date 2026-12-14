# -*- coding: utf-8 -*-
"""Regera só as cenas corrigidas da parte N (2 variações, vertical e horizontal).
Uso: python gen_fix.py N cena,cena,...   -> pN/img/cenaXX_v{3,4}_{v,h}.png"""
import os, sys, time
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ.setdefault('HF_HUB_CACHE', r'D:\caches\hf\hub')
import torch
from diffusers import StableDiffusionXLPipeline
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from parse_parte import parse
N = int(sys.argv[1]); WANT = {int(x) for x in sys.argv[2].split(',')}
OUT = os.path.join(HERE, f"p{N}", "img"); os.makedirs(OUT, exist_ok=True)
STYLE = "painted biblical illustration, oil painting, golden warm light, detailed, "
NEG = ("deformed, extra limbs, missing legs, extra fingers, fused fingers, bad hands, crooked eyes, asymmetric face, "
       "blurry, lowres, text, watermark, logo, cartoon, anime, Jesus, modern clothes, modern women, makeup, lipstick, "
       "coins, gold coins, money, treasure, gold, earrings, extra people, European castle, church tower, Italian village")
FMT = {"v": (832, 1216), "h": (1216, 832)}
EXTRA = {
    2: "ancient Near Eastern city of mud-brick walls and flat-roofed adobe houses, desert horizon, Assyrian style, no European architecture",
    6: "old wooden ship deck at harbor, a man in beige tunic opening a leather pouch and handing a few small shiny silver ingots to a ship captain, plain wooden table, no coins, no gold, hands with five fingers",
    10: "ancient wooden sailing ship tilted in a violent storm, huge waves, sailors pulling ropes with backs turned, rain, no close-up faces",
}
pipe = StableDiffusionXLPipeline.from_single_file("D:/models/sd_xl_base_1.0.safetensors", torch_dtype=torch.float16, use_safetensors=True)
pipe.enable_model_cpu_offload()
pipe.enable_attention_slicing()
for c in parse(N):
    if c["n"] not in WANT:
        continue
    prompt = STYLE + EXTRA.get(c["n"], "") + ", " + c["desc"]
    for var in (3, 4):
        for f, (w, h) in FMT.items():
            path = os.path.join(OUT, f"cena{c['n']:02d}_v{var}_{f}.png")
            if os.path.exists(path):
                continue
            t = time.time()
            img = pipe(prompt=prompt, negative_prompt=NEG, width=w, height=h, num_inference_steps=30,
                       guidance_scale=6.5, generator=torch.Generator("cpu").manual_seed(c["n"] * 100 + var * 7 + 3)).images[0]
            img.save(path)
            print("cena", c["n"], var, f, round(time.time() - t), "s", flush=True)
print("ok", flush=True)
