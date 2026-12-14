import os, sys, torch
for k in list(os.environ):
    if k.startswith(('HF_', 'HUGGING', 'TORCH', 'XDG')) and 'TOKEN' not in k:
        os.environ[k] = os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
from PIL import Image, ImageDraw
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import gerar_imagem_sdxl as g
from diffusers import StableDiffusionXLPipeline

NEG = "cartoon, anime, 3d render, low quality, blurry, watermark, text, deformed hands, extra fingers, distorted face, modern clothes, jesus, nude"
R = {
    "02b": ("happy beardless teenage hebrew boy with short curly black hair wearing a long ancient tunic coat with vertical stripes of red, blue, yellow and green, two wrinkled hands of his father resting on his shoulders, inside a desert tent",
            "girl, woman, beard, white hair, rainbow in the sky, suit, jacket"),
    "03b": ("several tied bundles of wheat leaning and bending toward one tall straight tied bundle of wheat in the middle, harvested field at dawn, golden dream glow",
            "people, house, hay bale, wreath, trees"),
}
pipe = StableDiffusionXLPipeline.from_single_file(g.MODEL, torch_dtype=torch.float16, use_safetensors=True, variant="fp16")
pipe.enable_attention_slicing()
pipe.enable_model_cpu_offload()
pipe.vae.enable_slicing()
pipe.vae.enable_tiling()
pipe.set_progress_bar_config(disable=True)
N = 6
im = Image.new('RGB', (220 * N, 322 * len(R)))
d = ImageDraw.Draw(im)
for r, (k, (prompt, neg)) in enumerate(R.items()):
    for s in range(N):
        out = os.path.join(D, 'cand', 'v_%sx_%d.png' % (k, s))
        pipe(prompt=prompt + ", cinematic classical oil painting, warm light", negative_prompt=neg + ", " + NEG,
             num_inference_steps=30, guidance_scale=7.5, width=832, height=1216,
             generator=torch.Generator("cpu").manual_seed(911 + r * 100 + s * 17)).images[0].save(out)
        print('ok', k, s, flush=True)
        im.paste(Image.open(out).resize((220, 322)), (s * 220, r * 322))
        d.rectangle([s * 220, r * 322, s * 220 + 70, r * 322 + 16], fill=0)
        d.text((s * 220 + 4, r * 322 + 2), '%s #%d' % (k, s), fill=(255, 255, 0))
im.save(os.path.join(D, 'sheets', 'x.jpg'), quality=82)
print('DONE', flush=True)
