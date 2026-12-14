# -*- coding: utf-8 -*-
# Gera as imagens das cenas (SDXL local, RTX 5060 Ti). Uso: py gen.py LISTA.json
# LISTA.json: [[nome, prompt, seed, w, h], ...]  -> salva em cand/<nome>_<seed>.png
import os, sys, json, time
for k in list(os.environ):
    if k.startswith(('HF_', 'HUGGING', 'TORCH', 'XDG')) and 'TOKEN' not in k:
        os.environ[k] = os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
os.environ['HF_HUB_OFFLINE'] = '1'
for k in list(os.environ):
    if 'PROXY' in k.upper():
        del os.environ[k]  # proxy SOCKS sem o pacote socksio quebra o cliente do HF; modelo é local
import torch
from diffusers import StableDiffusionXLPipeline

D = os.path.dirname(os.path.abspath(__file__))
MODEL = r"D:\models\sd_xl_base_1.0.safetensors"
NEG = ("cartoon, anime, illustration, low quality, blurry, jpeg artifacts, watermark, text, letters, logo, "
       "deformed hands, extra fingers, malformed hands, deformed face, asymmetric eyes, cross-eyed, distorted face, "
       "modern clothes, modern objects, neon colors, oversaturated, plastic skin, jesus, christ, halo")
STYLE = ", cinematic classical oil painting, warm golden light, biblical era, detailed, natural anatomy"

jobs = json.load(open(sys.argv[1], encoding="utf-8"))
pipe = StableDiffusionXLPipeline.from_single_file(MODEL, torch_dtype=torch.float16, use_safetensors=True, variant="fp16")
pipe.enable_attention_slicing()
pipe.enable_model_cpu_offload()
pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
pipe.set_progress_bar_config(disable=True)
for nome, prompt, seed, w, h in jobs:
    out = os.path.join(D, "cand", "%s_%d.png" % (nome, seed))
    if os.path.exists(out):
        continue
    t = time.time()
    img = pipe(prompt=prompt + STYLE, negative_prompt=NEG, num_inference_steps=28, guidance_scale=6.5,
               width=w, height=h, generator=torch.Generator("cpu").manual_seed(seed)).images[0]
    img.save(out)
    print("ok", nome, seed, round(time.time() - t), "s", flush=True)
print("DONE", flush=True)
