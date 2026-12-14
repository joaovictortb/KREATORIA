# -*- coding: utf-8 -*-
"""Cenas da parte 1 do Jonas, 11 cenas x 2 formatos, SDXL base na placa (sem IP-Adapter, sem API).
Regras do revisor: ação e lugar no início do prompt, persona curta no fim (limite de 77 tokens do CLIP).
Saída: p1/img/cenaNN_v11_{v,h}.png   Uso: python gen_p1_v11.py"""
import os, sys, time
os.environ["HF_HOME"] = r"D:\caches\hf"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_CACHE"] = r"D:\caches\hf\hub"
import torch
from diffusers import StableDiffusionXLPipeline
MODEL = r"D:\models\sd_xl_base_1.0.safetensors"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "p1", "img"); os.makedirs(OUT, exist_ok=True)
TAG = "v11"
SEED = 424242
STYLE = "painted biblical illustration, oil painting, golden warm light, sharp focus, professional composition"
PERS = "Jonas, a man in his forties, short brown hair, dark brown cloak, beige tunic"
PERS_FACE = "Jonas, a man in his forties, short brown hair, short stubble beard, tired expression, beige tunic"
CENAS = {
 1: ("Jonas from behind, standing on a Judean harbor pier looking out at the sea at sunrise, medium shot, leather bag on his shoulder", PERS, False),
 2: ("ancient Nineveh city walls of sun-dried adobe mud brick under a desert sky, wide shot, distant hills, flat roofs", "", False),
 3: ("Jonas from behind walking alone on a long dirt road that stretches to the horizon at sunset, wide shot", PERS, False),
 4: ("Jonas from behind turning away from a steep road, walking away with hurried steps, medium shot", PERS, False),
 5: ("wide shot of Joppa harbor, wooden sailing ship with furled sails, sailors carrying sacks onto the dock, Jonas small in the crowd seen from behind", PERS, False),
 6: ("wide shot of a wooden ship gangplank, Jonas from behind handing small silver pieces from a leather pouch to a bearded ship captain", PERS, False),
 7: ("Jonas from behind sitting alone in the dark ship hold, silhouette against a dim oil lamp, deep shadows", PERS, False),
 8: ("Jonas asleep on a straw mattress in the dim ship hold, face visible in profile, low oil lamp, medium shot", PERS_FACE, True),
 9: ("dark storm clouds over a violent sea, no sun, huge waves, wind-blown spray, sky darkening, wide shot, no people", "", False),
 10: ("wide shot of an ancient wooden ship tilting in a violent storm, enormous waves crashing on the hull, sailors seen from behind pulling ropes in heavy rain", "", False),
 11: ("Jonas waking with a start in a ship hold, face in shot, lightning flash behind him, medium shot", PERS_FACE, True),
}
NEG_BASE = ("deformed, extra limbs, missing legs, extra fingers, fused fingers, bad hands, crooked eyes, asymmetric face, "
            "blurry, lowres, text, watermark, logo, cartoon, anime, Jesus, halo, modern clothes, extra people, coins, gold coins, "
            "portrait, close-up, book, european architecture, red roof tiles, stone towers, church")
FMT = {"v": (832, 1216), "h": (1216, 832)}
pipe = StableDiffusionXLPipeline.from_single_file(MODEL, torch_dtype=torch.float16, use_safetensors=True, variant="fp16")
pipe.enable_model_cpu_offload(); pipe.enable_attention_slicing()
try:
    pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
except Exception as e:
    print("[w] vae", e, flush=True)
pipe.set_progress_bar_config(disable=True)
for n, (acao, pers, rosto) in CENAS.items():
    prompt = f"{acao}, {STYLE}" + (f", {pers}" if pers else "")
    neg = NEG_BASE
    if rosto:  # cenas 8 e 11 mostram o rosto: tira o que o proíbe
        neg = neg.replace("portrait, close-up, ", "")
    for f, (w, h) in FMT.items():
        path = os.path.join(OUT, f"cena{n:02d}_{TAG}_{f}.png")
        if os.path.exists(path):
            continue
        t = time.time()
        img = pipe(prompt=prompt, negative_prompt=neg, width=w, height=h, num_inference_steps=34,
                   guidance_scale=6.5, generator=torch.Generator("cpu").manual_seed(SEED)).images[0]
        img.save(path)
        print("ok", n, f, round(time.time() - t), "s", flush=True)
print("DONE", flush=True)
