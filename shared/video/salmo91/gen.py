# imagens do Salmo 91: o MESMO avo (e a mesma avo) em todas as cenas -> descricao e roupa fixas
# uso: python gen.py N_candidatos [codigo ...]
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

ELE = "a 70 year old brazilian grandfather with short white hair and short white beard, mustard yellow knit cardigan over a white shirt"
ELA = "a 68 year old brazilian grandmother with grey hair in a bun, dusty blue knit shawl"
STYLE = ", cinematic realistic oil painting, warm golden light, highly detailed, vertical composition"
NEG = "cartoon, anime, 3d render, low quality, blurry, watermark, text, letters, deformed hands, extra fingers, extra limbs, distorted face, jesus, halo, nude"
R = {
    "01a": "simple family house window at dusk seen from inside, lit oil lamp and an open bible on a wooden table, " + ELE + " standing by the window",
    "02a": ELE + ", sitting and resting peacefully in the shade under a huge old tree, eyes closed, wide green field",
    "03a": "a massive ancient stone fortress on top of a mountain, morning sun rays, dramatic sky, no people",
    "03b": ELE + ", seen from behind, looking up at a great stone fortress on a mountain at sunrise",
    "04a": "close-up of a mother hen with spread wings sheltering small yellow chicks under her feathers, straw, soft light",
    "05a": "night bedroom, a young brazilian mother gently covering her sleeping little son with a blanket, soft lamp light, moonlight at the window",
    "06a": ELE + ", walking with a wooden cane along a country dirt road, two tall angels of soft light with large white wings walking beside him, faces not visible",
    "07a": ELE + ", close-up, eyes closed, wrinkled hands clasped in prayer over an open bible, candle light, dark room",
    "08a": ELE + " and " + ELA + ", holding hands sitting on a wooden porch bench watching the sunrise",
    "08b": ELE + " and " + ELA + ", praying together with eyes closed at a wooden kitchen table, open bible, morning light from the window",
    "09a": ELE + " and " + ELA + ", with their daughter and little grandson, family embracing at the front door of a simple house, golden morning",
}
N = int(sys.argv[1])
keys = sys.argv[2:] or list(R)
pipe = StableDiffusionXLPipeline.from_single_file(g.MODEL, torch_dtype=torch.float16, use_safetensors=True, variant="fp16")
pipe.enable_attention_slicing()
pipe.enable_model_cpu_offload()
pipe.vae.enable_slicing()
pipe.vae.enable_tiling()
pipe.set_progress_bar_config(disable=True)
for d in ('cand', 'sheets', 'img', 'depth'):
    os.makedirs(os.path.join(D, d), exist_ok=True)
sheet = Image.new('RGB', (260 * N, 380 * len(keys)))
dr = ImageDraw.Draw(sheet)
for r, k in enumerate(keys):
    for s in range(N):
        out = os.path.join(D, 'cand', 'v_%s_%d.png' % (k, s))
        try:
            Image.open(out).load()
            ok = True
        except Exception:
            ok = False
        if not ok:
            pipe(prompt=R[k] + STYLE, negative_prompt=NEG, num_inference_steps=28, guidance_scale=7.0, width=832, height=1216,
                 generator=torch.Generator("cpu").manual_seed(4242 + s * 31)).images[0].save(out)
        print('ok', k, s, flush=True)
        sheet.paste(Image.open(out).resize((260, 380)), (s * 260, r * 380))
        dr.rectangle([s * 260, r * 380, s * 260 + 70, r * 380 + 16], fill=0)
        dr.text((s * 260 + 4, r * 380 + 2), '%s #%d' % (k, s), fill=(255, 255, 0))
    sheet.save(os.path.join(D, 'sheets', 'cand.jpg'), quality=85)
print('DONE', flush=True)
