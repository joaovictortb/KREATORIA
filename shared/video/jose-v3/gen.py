import os,json,torch,sys
for k in list(os.environ):
    if k.startswith(('HF_','HUGGING','TORCH','XDG')) and 'TOKEN' not in k: os.environ[k]=os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from diffusers import StableDiffusionXLPipeline
D=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import gerar_imagem_sdxl as g
S=json.load(open(D+r"\cenas.json"))
pipe=StableDiffusionXLPipeline.from_single_file(g.MODEL,torch_dtype=torch.float16,use_safetensors=True,variant="fp16")
pipe.enable_attention_slicing(); pipe.enable_model_cpu_offload(); pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
pipe.set_progress_bar_config(disable=True)
STY=", biblical epic, cinematic classical painting, highly detailed ancient setting, warm golden sepia light, volumetric rays, reverent sacred atmosphere"
NEG="cartoon, anime, 3d render, toy, low quality, blurry, watermark, text, letters, deformed hands, extra fingers, extra limbs, distorted face, face closeup, modern clothes, modern objects, jesus, neon, nude"
only=[a for a in sys.argv[1:]]
for o,(w,h) in (("v",(832,1216)),("h",(1344,768))):
    for i,p in enumerate(S):
        out=D+r"\img\%s%02d.png"%(o,i)
        if os.path.exists(out): continue
        img=pipe(prompt=p+STY,negative_prompt=NEG,num_inference_steps=28,guidance_scale=6.5,width=w,height=h,generator=torch.Generator("cpu").manual_seed(1500+i)).images[0]
        img.save(out); print("ok",o,i,flush=True)
print("DONE",flush=True)
