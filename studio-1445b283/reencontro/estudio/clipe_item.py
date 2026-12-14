"""Clipe de UM item do estúdio v2: anima uma imagem aprovada com um prompt de movimento.

Uso: python -m estudio.clipe_item <saida.mp4> --imagem <img.png> --movimento "..." [--seed N] [--formato v|h]

Mesma receita de modelo (LTX-Video 2B distilled fp8, 97 quadros, 24 fps) e mesma trava de GPU
de estudio/animacao. Diferença: não lê série nem registro; recebe a imagem e o movimento prontos.
Não mexe no animacao.py do José/Filho, que segue como está.
"""
import argparse, gc, os, time

from .gpu import trava_gpu

M = r"D:\models\ltx"
NEG = "worst quality, inconsistent motion, blurry, jittery, distorted, morphing, deformed, text, watermark"
TAM = {"v": (512, 896), "h": (896, 512)}
TIMESTEPS = [1000, 993.7, 987.5, 981.25, 975, 909.4, 725, 421.9]
QUADROS = 97
FPS = 24


def _recortar(img, w, h):
    """Redimensiona e corta no centro para o formato do clipe (PIL já importado por quem chama)."""
    from PIL import Image
    k = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def gerar(imagem, movimento, saida, seed, formato="v"):
    with trava_gpu(f"clipe-item {os.path.basename(saida)}"):
        import torch
        from PIL import Image
        from safetensors.torch import load_file
        from transformers import T5EncoderModel, T5Config, AutoTokenizer
        from accelerate import init_empty_weights
        from diffusers import LTXConditionPipeline
        from diffusers.utils import export_to_video

        t0 = time.time()
        w, h = TAM[formato]
        tok = AutoTokenizer.from_pretrained(M + r"\tokenizer")
        cfg = T5Config.from_json_file(M + r"\text_encoder\config.json")
        with init_empty_weights(include_buffers=False):
            te = T5EncoderModel(cfg)
        sd = load_file(M + r"\t5xxl_fp8_e4m3fn.safetensors")
        sd = {k: (v.to(torch.bfloat16) if v.is_floating_point() else v) for k, v in sd.items() if k != "spiece_model"}
        sd.setdefault("encoder.embed_tokens.weight", sd.get("shared.weight"))
        te.load_state_dict(sd, strict=False, assign=True)
        te.to(torch.bfloat16).eval()
        with torch.no_grad():
            x = tok(movimento, padding="max_length", max_length=128, truncation=True, return_tensors="pt")
            emb, mask = te(x.input_ids)[0], x.attention_mask
        del te, sd
        gc.collect()  # o codificador de texto sai da memória antes do modelo de vídeo entrar

        pipe = LTXConditionPipeline.from_single_file(M + r"\ltxv-2b-0.9.8-distilled-fp8.safetensors", text_encoder=None,
                                                     tokenizer=tok, torch_dtype=torch.bfloat16)
        pipe.enable_model_cpu_offload()
        pipe.vae.enable_tiling()
        frames = pipe(image=_recortar(Image.open(imagem).convert("RGB"), w, h),
                      prompt_embeds=emb.to("cuda"), prompt_attention_mask=mask.to("cuda"),
                      width=w, height=h, num_frames=QUADROS, frame_rate=FPS,
                      timesteps=TIMESTEPS, guidance_scale=1.0, decode_timestep=0.05, decode_noise_scale=0.025,
                      generator=torch.Generator("cpu").manual_seed(seed)).frames[0]
        os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
        export_to_video(frames, saida, fps=FPS)
        print(f"clipe pronto em {round(time.time() - t0)} s: {saida}", flush=True)
        del pipe
        gc.collect()
        torch.cuda.empty_cache()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("saida")
    ap.add_argument("--imagem", required=True)
    ap.add_argument("--movimento", required=True)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--formato", default="v", choices=sorted(TAM))
    a = ap.parse_args(argv)
    movimento = a.movimento.strip()
    if not movimento:
        raise SystemExit("movimento vazio")
    gerar(a.imagem, movimento, a.saida, a.seed, a.formato)


if __name__ == "__main__":
    main()
