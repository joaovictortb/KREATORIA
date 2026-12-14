import os,json,torch,sys
for k in list(os.environ):
    if k.startswith(('HF_','HUGGING','TORCH','XDG')) and 'TOKEN' not in k: os.environ[k]=os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from diffusers import StableDiffusionXLPipeline
D=os.path.dirname(os.path.abspath(__file__)); os.makedirs(D+r"\cand",exist_ok=True)
sys.path.insert(0,r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import gerar_imagem_sdxl as g
P=json.load(open(D+r"\cenas_frase.json")); keys=sys.argv[1].split(','); o=sys.argv[2]; n=int(sys.argv[3])
pipe=StableDiffusionXLPipeline.from_single_file(g.MODEL,torch_dtype=torch.float16,use_safetensors=True,variant="fp16")
pipe.enable_attention_slicing(); pipe.enable_model_cpu_offload(); pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
pipe.set_progress_bar_config(disable=True)
STY=", biblical epic, cinematic classical painting, ancient Canaan, warm golden light, highly detailed"
NEG="cartoon, anime, 3d render, low quality, blurry, watermark, text, deformed hands, extra fingers, extra limbs, distorted face, modern clothes, jesus, nude, crowd, army, battle, sword, spear, weapons"
w,h=(832,1216) if o=='v' else (1344,768)
for k in keys:
    for s in range(n):
        out=D+r"\cand\%s_%s_%d.png"%(o,k,s)
        if os.path.exists(out): continue
        pipe(prompt=P[k]+STY,negative_prompt=NEG,num_inference_steps=28,guidance_scale=7,width=w,height=h,generator=torch.Generator("cpu").manual_seed(40+s*97)).images[0].save(out); print(out,flush=True)
