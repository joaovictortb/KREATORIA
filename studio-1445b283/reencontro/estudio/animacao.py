"""Etapa ANIMAÇÃO: LTX-Video 2B (distilled fp8), imagem da cena -> clipe de 4 s com movimento.
Uso: python -m estudio.animacao <serie> <parte> [--formatos v]
Só para cenas com "anima" (prompt de movimento) em cenas_pN.json. Saída: pN/clips/cenaXX_{v,h}.mp4.
Registro pN/clips/registro.json: refaz o clipe se a imagem ou o prompt de movimento mudar.
Base: shared/video/jose-v3/ltx.py (os camelos do José, parte 1)."""
import argparse, gc, hashlib, json, os, time

from .gpu import trava_gpu
from .serie import Serie

M = r"D:\models\ltx"
NEG = "worst quality, inconsistent motion, blurry, jittery, distorted, morphing, deformed, text, watermark"
TAM = {"v": (512, 896), "h": (896, 512)}


def assinatura(img, prompt):
    h = hashlib.sha1(open(img, "rb").read()); h.update(prompt.encode())
    return h.hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("serie"); ap.add_argument("parte", type=int); ap.add_argument("--formatos", default="v,h")
    a = ap.parse_args()
    for k in list(os.environ):
        if k.startswith(("HF_", "HUGGING", "TORCH", "XDG")) and "TOKEN" not in k:
            os.environ[k] = os.environ[k].strip('"')
    os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"
    s = Serie.abrir(a.serie); P = s.parte(a.parte)
    pasta = os.path.join(P, "clips"); os.makedirs(pasta, exist_ok=True)
    arq_reg = os.path.join(pasta, "registro.json")
    reg = json.load(open(arq_reg, encoding="utf-8")) if os.path.exists(arq_reg) else {}
    fila = []
    for n, c in sorted(s.cenas(a.parte).items()):
        if not c.get("anima"):
            continue
        for f in a.formatos.split(","):
            img = os.path.join(P, "img", f"cena{n:02d}_{f}.png")
            out = os.path.join(pasta, f"cena{n:02d}_{f}.mp4")
            if reg.get(os.path.basename(out)) != assinatura(img, c["anima"]) or not os.path.exists(out):
                fila.append((n, f, img, out, c["anima"]))
    if not fila:
        print("animação: nada a fazer", flush=True); return
    with trava_gpu(f"animação {s.slug} p{a.parte}"):
        import torch
        from PIL import Image
        from safetensors.torch import load_file
        from transformers import T5EncoderModel, T5Config, AutoTokenizer
        from accelerate import init_empty_weights
        from diffusers import LTXConditionPipeline
        from diffusers.utils import export_to_video
        tok = AutoTokenizer.from_pretrained(M + r"\tokenizer")
        cfg = T5Config.from_json_file(M + r"\text_encoder\config.json")
        with init_empty_weights(include_buffers=False):
            te = T5EncoderModel(cfg)
        sd = load_file(M + r"\t5xxl_fp8_e4m3fn.safetensors")
        sd = {k: (v.to(torch.bfloat16) if v.is_floating_point() else v) for k, v in sd.items() if k != "spiece_model"}
        sd.setdefault("encoder.embed_tokens.weight", sd.get("shared.weight"))
        te.load_state_dict(sd, strict=False, assign=True); te.to(torch.bfloat16).eval()

        def enc(t):
            x = tok(t, padding="max_length", max_length=128, truncation=True, return_tensors="pt")
            with torch.no_grad():
                return te(x.input_ids)[0], x.attention_mask

        E = {p: enc(p) for *_, p in fila}
        del te, sd; gc.collect()   # o codificador de texto sai da memória antes do modelo de vídeo entrar
        pipe = LTXConditionPipeline.from_single_file(M + r"\ltxv-2b-0.9.8-distilled-fp8.safetensors", text_encoder=None,
                                                     tokenizer=tok, torch_dtype=torch.bfloat16)
        pipe.enable_model_cpu_offload(); pipe.vae.enable_tiling()
        for i, (n, f, img, out, prompt) in enumerate(fila, 1):
            t = time.time(); w, h = TAM[f]
            im = Image.open(img).convert("RGB")
            k = max(w / im.width, h / im.height); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
            l, tp = (im.width - w) // 2, (im.height - h) // 2; im = im.crop((l, tp, l + w, tp + h))
            e, m = E[prompt]
            fr = pipe(image=im, prompt_embeds=e.to("cuda"), prompt_attention_mask=m.to("cuda"), width=w, height=h,
                      num_frames=97, frame_rate=24, timesteps=[1000, 993.7, 987.5, 981.25, 975, 909.4, 725, 421.9],
                      guidance_scale=1.0, decode_timestep=0.05, decode_noise_scale=0.025,
                      generator=torch.Generator("cpu").manual_seed(7)).frames[0]
            export_to_video(fr, out, fps=24, quality=9)
            reg[os.path.basename(out)] = assinatura(img, prompt)
            json.dump(reg, open(arq_reg, "w", encoding="utf-8"), indent=1)
            print(f"clipe {i} de {len(fila)} pronto: cena {n} ({f}) em {round(time.time() - t)} s", flush=True)


if __name__ == "__main__":
    main()
