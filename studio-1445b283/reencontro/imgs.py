# -*- coding: utf-8 -*-
"""Imagens dos 3 videos com SDXL local (gerar_imagem_sdxl.py usa o mesmo modelo).
Cada video usa a MESMA personagem (descricao fixa + seed fixa por video) em todas as cenas.
Gera 2 formatos por cena: paisagem 1216x832 (YouTube) e retrato 832x1216 (vertical).
Saida: reencontro/work/<video>/img<i>_h.png e img<i>_v.png"""
import os, sys, time
for _k in ('HF_HOME', 'HF_HUB_CACHE', 'HUGGINGFACE_HUB_CACHE'):
    if os.environ.get(_k): os.environ[_k] = os.environ[_k].strip('"')
os.environ.setdefault('HF_HUB_CACHE', r'D:\caches\hf\hub')
import torch
from diffusers import StableDiffusionXLPipeline

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = "D:/models/sd_xl_base_1.0.safetensors"
NEG = ("cartoon, anime, illustration, low quality, blurry, jpeg artifacts, watermark, text, letters, logo, "
       "deformed hands, extra fingers, distorted face, modern clothes, neon colors, oversaturated, plastic skin, "
       "multiple faces, Jesus")
STYLE = "cinematic photograph, soft golden light, warm tones, shallow depth of field, realistic, "

CHAR = {
    "salmo91": ("an elderly Brazilian man, about seventy years old, white hair, short white beard, kind wrinkled face, "
                "simple cream linen shirt, "),
    "jose": ("Joseph, a young Hebrew man in his twenties, dark curly hair, short beard, ancient linen robes, "
             "dignified kind face, "),
    "reflexao": ("a middle-aged Brazilian man, gray temples, calm thoughtful face, plain beige linen shirt, "),
    "jose1": ("Joseph, a young Hebrew man in his twenties, dark curly hair, short beard, ancient linen robes, "
              "dignified kind face, "),
}

CENAS = {
    "jose1": [
        "a young man with dark curly hair, ancient Hebrew family tent camp, ten older brothers watching him with envy and resentment, golden hour",
        "an elderly bearded man in ancient robes handing a young man a long robe of many colors, warm family tent, loving gaze",
        "a young man telling his dream to his brothers in a bright field, wheat sheaves bowing toward his sheaf, tense brothers",
        "ten brothers pulling a young man by the arms toward a dry stone pit in a desert field, merchants with camels in the distance",
        "an elderly bearded man weeping in grief, holding a torn colorful robe stained with blood, ancient Hebrew tent, dim light",
        "a young man in clean white linen serving in an Egyptian officer's house, ancient Egyptian palace courtyard, dignified",
        "a young man in a stone prison cell, a small window of light, chains on the floor, ancient Egypt, sorrowful but dignified",
        "a young man standing at a window in an Egyptian palace at sunrise, looking hopeful, ancient Egypt, warm light",
    ],
    "salmo91": [
        "sitting by a window at dawn, an open Bible on his lap, a cozy old wooden room",
        "walking slowly under a great old tree in a quiet green field at sunrise, the big tree shades him",
        "standing on a rocky hilltop with a stone fortress in the distance, looking at a golden sunrise",
        "kneeling in prayer beside a family dinner table in a warm home, candle light",
        "smiling and hugging a little grandchild at sunset in a garden, warm family moment",
    ],
    "jose": [
        "young man in a colorful striped coat being led away by merchants with camels across the desert, sad, ancient Near East",
        "young man in a stone prison cell, a small window of light, dignified, ancient Egypt",
        "young man seated on a golden throne as governor of Egypt, gold collar, ancient Egyptian palace hall",
        "young man facing ten bearded brothers in tunics kneeling before him, ancient Egyptian hall, tense moment",
        "young man embracing an older bearded man in tears, ancient Egypt, emotional reunion, warm light",
        "young man with his brothers and father in a warm family reunion at sunset, hope, ancient Egypt",
    ],
    "reflexao": [
        "sitting alone at a wooden table, a cup of coffee, thinking, soft morning light by a window",
        "standing at a doorway, looking at a family photo on the wall, thoughtful",
        "two hands clasped together on a table, warm family kitchen, forgiveness",
        "a phone on a table, he is about to make a call, warm soft light, hopeful",
        "walking with his family along a sunset path, peaceful, looking ahead",
    ],
}
SEED = {"salmo91": 9101, "jose": 9202, "jose1": 9202, "reflexao": 9303}


def main(names):
    t0 = time.time()
    pipe = StableDiffusionXLPipeline.from_single_file(MODEL, torch_dtype=torch.float16,
                                                      use_safetensors=True, variant="fp16")
    pipe.enable_model_cpu_offload()
    pipe.enable_attention_slicing()
    pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
    pipe.set_progress_bar_config(disable=True)
    print("modelo carregado %.0fs" % (time.time() - t0), flush=True)
    for name in names:
        out = os.path.join(HERE, "work", name)
        os.makedirs(out, exist_ok=True)
        for i, cena in enumerate(CENAS[name]):
            prompt = STYLE + CHAR[name] + cena
            for tag, (w, h) in [("h", (1024, 672)), ("v", (672, 1024))]:
                p = os.path.join(out, "img%d_%s.png" % (i, tag))
                if os.path.exists(p):
                    continue
                gen = torch.Generator(device="cuda").manual_seed(SEED[name])   # mesma seed = mesma personagem
                img = pipe(prompt=prompt, negative_prompt=NEG, num_inference_steps=22, guidance_scale=6.0,
                           width=w, height=h, generator=gen).images[0]
                img.save(p)
                print(name, i, tag, "ok %.0fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(CENAS))
