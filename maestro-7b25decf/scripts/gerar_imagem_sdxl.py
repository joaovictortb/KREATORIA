# -*- coding: utf-8 -*-
"""
Gerador de imagem local (SDXL base 1.0) na RTX 5060 Ti.

Uso:
    python gerar_imagem_sdxl.py --prompt "..." --out "C:/caminho/saida.png" [--seed 42] [--steps 25] [--w 832] [--h 1216] [--n 1]

Modelo: D:\\models\\sd_xl_base_1.0.safetensors
VRAM alvo: 8 GB (fp16 + attention slicing)
"""
import argparse
import os
import sys
import time

import torch
from diffusers import StableDiffusionXLPipeline, AutoencoderKL

MODEL = r"D:\models\sd_xl_base_1.0.safetensors"

# Estilo base do perfil (luz real, atmosfera de gravura/fotografia clássica, sem rosto de Jesus)
NEGATIVO = (
    "cartoon, anime, illustration, low quality, blurry, jpeg artifacts, watermark, "
    "text, letters, logo, deformed hands, extra fingers, distorted face, "
    "modern clothes, modern objects, neon colors, oversaturated, plastic skin"
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--negative", default=NEGATIVO)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--steps", type=int, default=25)
    ap.add_argument("--cfg", type=float, default=5.5)
    ap.add_argument("--w", type=int, default=832)
    ap.add_argument("--h", type=int, default=1216)
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--offload", action="store_true", help="model_cpu_offload (recomendado em 8 GB de VRAM)")
    args = ap.parse_args()

    if not os.path.isfile(MODEL):
        sys.exit(f"modelo nao encontrado: {MODEL}")

    t0 = time.time()
    pipe = StableDiffusionXLPipeline.from_single_file(
        MODEL,
        torch_dtype=torch.float16,
        use_safetensors=True,
        variant="fp16",
    )
    pipe.enable_attention_slicing()
    if args.offload:
        pipe.enable_model_cpu_offload()
        print("[i] model_cpu_offload ativo (pesos na RAM, streaming para a GPU)", flush=True)
    else:
        pipe.to("cuda")
    try:
        pipe.vae.enable_slicing()
        pipe.vae.enable_tiling()
    except Exception as e:
        print("[w] vae slicing/tiling:", e)
    # menos risco de pico de VRAM no decode do VAE
    pipe.set_progress_bar_config(disable=True)
    print(f"[i] modelo carregado em {time.time()-t0:.1f}s", flush=True)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    seeds = []
    for i in range(args.n):
        seed = (args.seed + i) if args.seed is not None else int(time.time() * 1000) % (2**31 - 1) + i
        gen = torch.Generator(device="cuda").manual_seed(seed)
        ts = time.time()
        img = pipe(
            prompt=args.prompt,
            negative_prompt=args.negative,
            num_inference_steps=args.steps,
            guidance_scale=args.cfg,
            width=args.w,
            height=args.h,
            generator=gen,
        ).images[0]
        out = args.out if args.n == 1 else args.out.replace(".png", f"_{i}.png")
        img.save(out)
        seeds.append(seed)
        print(f"[ok] {out} | seed={seed} | {time.time()-ts:.1f}s", flush=True)

    if torch.cuda.is_available():
        print(f"[i] VRAM pico: {torch.cuda.max_memory_allocated()/1024**3:.2f} GB")
    print("SEEDS", seeds)


if __name__ == "__main__":
    main()
