# -*- coding: utf-8 -*-
"""Parte 1 do Jonas, refacao v12 (reprovadas pelo revisor na folha v11).
SDXL base na placa, sem IP-Adapter, sem API. 3 seeds por cena.
Saida: p1/img/cenaNN_v12_{f}.png (seed 424242) e cenaNN_v12s2_{f}.png, cenaNN_v12s3_{f}.png
Cenas: horizontal 1-4; vertical e horizontal 5,6,7,8,10,11."""
import os, time
os.environ["HF_HOME"] = r"D:\caches\hf"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_CACHE"] = r"D:\caches\hf\hub"
import torch
from diffusers import StableDiffusionXLPipeline
MODEL = r"D:\models\sd_xl_base_1.0.safetensors"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "p1", "img"); os.makedirs(OUT, exist_ok=True)
SEEDS = [("", 424242), ("s2", 77001), ("s3", 13579)]
STYLE = "painted biblical illustration, oil painting, golden warm light, sharp focus, professional composition"
PERS = "Jonas, a man in his forties, short brown hair, dark brown cloak, beige tunic"
PERS_FACE = "Jonas, a man in his forties, short brown hair, short stubble beard, tired expression, beige tunic"
BACK = "back to camera, face hidden, "
CENAS = {
 1: ("Jonas from behind, back to camera, standing on a Judean harbor pier looking out at the sea at sunrise, medium shot, leather bag on his shoulder", PERS, False, "h"),
 2: ("ancient city of Nineveh, sun-dried adobe mud brick walls and houses in the desert, wide shot, distant dunes, flat adobe roofs, no stone, no towers", "", False, "h"),
 3: ("Jonas from behind, back to camera, walking alone on a long dirt road that stretches to the horizon at sunset, wide shot", PERS, False, "h"),
 4: ("Jonas from behind, back to camera, turning away from a steep road, walking away with hurried steps, medium shot", PERS, False, "h"),
 5: ("wide shot of Joppa harbor, wooden sailing ship with furled sails, sailors carrying sacks onto the dock, tiny Jonas from behind in the crowd, far away", PERS, False, "vh"),
 6: ("wide shot of a wooden ship gangplank, tiny Jonas from behind handing small silver pieces to a bearded ship captain, far away", PERS, False, "vh"),
 7: ("Jonas from behind, back to camera, sitting alone in the dark ship hold, silhouette against a dim oil lamp, deep shadows", PERS, False, "vh"),
 8: ("Jonas asleep on a straw mattress in the dim ship hold, face visible in profile, low oil lamp, medium shot", PERS_FACE, True, "vh"),
 10: ("wide shot of an ancient wooden ship tilting in a violent storm, enormous waves crashing on the hull, sailors seen from behind pulling ropes in heavy rain, far away", "", False, "vh"),
 11: ("Jonas waking with a start in a ship hold, face in shot, lightning flash behind him, medium shot", PERS_FACE, True, "vh"),
}
NEG_BASE = ("deformed, extra limbs, missing legs, extra fingers, fused fingers, bad hands, crooked eyes, asymmetric face, "
            "blurry, lowres, text, watermark, logo, cartoon, anime, Jesus, halo, modern clothes, extra people, coins, gold coins, "
            "portrait, close-up, book, european architecture, red roof tiles, stone towers, church")
NEG_BACK = NEG_BASE + ", face visible, front view, looking at camera"
FMT = {"v": (832, 1216), "h": (1216, 832)}
pipe = StableDiffusionXLPipeline.from_single_file(MODEL, torch_dtype=torch.float16, use_safetensors=True, variant="fp16")
pipe.enable_model_cpu_offload(); pipe.enable_attention_slicing()
try:
    pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
except Exception as e:
    print("[w] vae", e, flush=True)
pipe.set_progress_bar_config(disable=True)
jobs = []
for n, (acao, pers, rosto, fmts) in CENAS.items():
    for f in fmts:
        for tag, seed in SEEDS:
            jobs.append((n, f, tag, seed, acao, pers, rosto))
for n, f, tag, seed, acao, pers, rosto in jobs:
    name = f"cena{n:02d}_v12{tag}_{f}.png"
    path = os.path.join(OUT, name)
    if os.path.exists(path):
        continue
    back = "back to camera" in acao
    prompt = (BACK if back and not rosto else "") + f"{acao}, {STYLE}" + (f", {pers}" if pers else "")
    neg = NEG_BASE if rosto else NEG_BACK if back else NEG_BASE
    if rosto:
        neg = neg.replace("portrait, close-up, ", "")
    w, h = FMT[f]
    t = time.time()
    img = pipe(prompt=prompt, negative_prompt=neg, width=w, height=h, num_inference_steps=34,
               guidance_scale=6.5, generator=torch.Generator("cpu").manual_seed(seed)).images[0]
    img.save(path)
    print("ok", name, round(time.time() - t), "s", flush=True)
print("DONE", flush=True)
