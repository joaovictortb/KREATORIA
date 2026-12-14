# -*- coding: utf-8 -*-
"""Gera as cenas de uma parte (SDXL + IP-Adapter Plus Face, seed fixa) a partir de cenas_pN.json.
Prompt: cena primeiro (inglês), personagem curto, estilo por último. ip = força do rosto (0 = cena sem Jonas).
Uso: python gen_cenas.py N TAG [cenas]   ex.: python gen_cenas.py 3 v10 2,8   -> pN/img/cenaXX_TAG_{v,h}.png"""
import json, os, sys, time
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['HF_HOME'] = os.environ.get('HF_HOME', r'D:\caches\hf').strip('"')
os.environ['HF_HUB_CACHE'] = os.environ.get('HF_HUB_CACHE', r'D:\caches\hf\hub').strip('"')
import torch
from diffusers import StableDiffusionXLPipeline
from diffusers.utils import load_image

HERE = os.path.dirname(os.path.abspath(__file__))
N, TAG = int(sys.argv[1]), sys.argv[2]
QUAIS = {int(x) for x in sys.argv[3].split(",")} if len(sys.argv) > 3 else None
FORMATOS = sys.argv[4].split(",") if len(sys.argv) > 4 else ["v", "h"]
CENAS = json.load(open(os.path.join(HERE, f"cenas_p{N}.json"), encoding="utf-8"))["cenas"]
# Refação: cenas_pN_TAG.json (se existir) substitui só as cenas que ele traz.
_extra = os.path.join(HERE, f"cenas_p{N}_{TAG}.json")
if os.path.exists(_extra):
    CENAS.update(json.load(open(_extra, encoding="utf-8"))["cenas"])
# v10 mantém a seed original; outras tags mudam a seed para a refação não repetir a mesma imagem.
SEED = 424242 if TAG == "v10" else 424242 + sum(ord(ch) * 31 for ch in TAG)
OUT = os.path.join(HERE, f"p{N}", "img"); os.makedirs(OUT, exist_ok=True)
REF = load_image(os.path.join(HERE, "ref", "jonas_referencia.png"))
PERSONAGEM = "Jonah: Hebrew man in his forties, short brown hair, short beard, beige linen tunic, dark brown cloak"
ESTILO = "oil painting of a biblical scene"   # vai no COMEÇO: o rosto do IP-Adapter puxa para foto de estúdio
NEG = ("deformed, extra limbs, extra fingers, fused fingers, bad hands, crooked eyes, blurry, lowres, text, "
       "watermark, logo, cartoon, anime, modern clothes, extra people, duplicate person, "
       "studio portrait, plain backdrop, studio lighting, photograph")
FMT = {"v": (832, 1216), "h": (1216, 832)}

pipe = StableDiffusionXLPipeline.from_single_file("D:/models/sd_xl_base_1.0.safetensors",
                                                  torch_dtype=torch.float16, use_safetensors=True)
pipe.load_ip_adapter(r"D:\models\ip-adapter", subfolder="sdxl_models",
                     weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors", image_encoder_folder="models/image_encoder")
pipe.enable_model_cpu_offload()  # sem attention_slicing: ele quebra os processadores do IP-Adapter
pipe.vae.enable_tiling()  # decodifica em blocos: menos memória da placa
pipe.set_progress_bar_config(disable=True)

fila = [(int(k), v) for k, v in sorted(CENAS.items(), key=lambda x: int(x[0])) if QUAIS is None or int(k) in QUAIS]
total = len(fila) * len(FORMATOS)
feitas = 0
for n, c in fila:
    tem_jonas = c["ip"] > 0 or c.get("personagem", False)
    prompt = ", ".join(x for x in [ESTILO, c["prompt"], PERSONAGEM if tem_jonas else "", "dramatic cinematic light, detailed"] if x)
    tokens = len(pipe.tokenizer(prompt).input_ids)
    if tokens > 77:
        print(f"AVISO cena {n}: prompt com {tokens} tokens, o fim será cortado", flush=True)
    neg = NEG + ("" if "close-up" in c["prompt"] else ", close-up portrait, headshot") + (", " + c["neg"] if c.get("neg") else "")
    pipe.set_ip_adapter_scale(c["ip"])
    for f in FORMATOS:
        w, h = FMT[f]
        caminho = os.path.join(OUT, f"cena{n:02d}_{TAG}_{f}.png")
        feitas += 1
        if os.path.exists(caminho):
            continue
        t = time.time()
        img = pipe(prompt=prompt, negative_prompt=neg, width=w, height=h, num_inference_steps=32, guidance_scale=6.5,
                   ip_adapter_image=[REF], generator=torch.Generator("cpu").manual_seed(c.get("seed", SEED))).images[0]
        img.save(caminho)
        print(f"cena {feitas} de {total} pronta: cena{n:02d}_{TAG}_{f}.png ({round(time.time() - t)} s)", flush=True)
print("ok", flush=True)
