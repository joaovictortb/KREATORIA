# -*- coding: utf-8 -*-
# Imagem de referência do Jonas (SDXL local, seed fixa). Saída: jonas/ref/jonas_ref.png
import os, time
os.environ['HF_HUB_OFFLINE']='1'
os.environ.setdefault('HF_HUB_CACHE', r'D:\caches\hf\hub')
import torch
from diffusers import StableDiffusionXLPipeline
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "ref"); os.makedirs(OUT, exist_ok=True)
MODEL = "D:/models/sd_xl_base_1.0.safetensors"
PROMPT = ("cinematic photograph, soft golden light, realistic, a Hebrew man named Jonah in his forties, "
          "dark brown hair, short dark beard, calm serious face, kind eyes, simple plain beige linen tunic, "
          "brown wool cloak over shoulders, full body portrait, standing, ancient Near East, plain background, "
          "sharp focus, detailed face, natural hands")
NEG = ("cartoon, anime, illustration, low quality, blurry, lowres, deformed, extra limbs, missing legs, extra fingers, "
       "crooked eyes, asymmetric face, distorted face, text, watermark, logo, modern clothes, Jesus")
import sys; SEED=int(sys.argv[1])
pipe = StableDiffusionXLPipeline.from_single_file(MODEL, torch_dtype=torch.float16, use_safetensors=True)
pipe.enable_model_cpu_offload()
t = time.time()
img = pipe(prompt=PROMPT, negative_prompt=NEG, width=832, height=1216, num_inference_steps=35,
           guidance_scale=6.5, generator=torch.Generator("cpu").manual_seed(SEED)).images[0]
img.save(os.path.join(OUT, f"jonas_ref_{SEED}.png"))
print("ok", round(time.time() - t), "s")
