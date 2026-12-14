import os,sys,json,torch
for k in list(os.environ):
    if k.startswith(('HF_','HUGGING','TORCH','XDG')) and 'TOKEN' not in k: os.environ[k]=os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from PIL import Image, ImageDraw
D=os.path.dirname(os.path.abspath(__file__))
for d in ('cand','sheets'): os.makedirs(os.path.join(D,d),exist_ok=True)
sys.path.insert(0,r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import gerar_imagem_sdxl as g
from diffusers import StableDiffusionXLPipeline
S=json.load(open(os.path.join(D,'shots.json'),encoding='utf8'))
STY=", biblical epic, cinematic classical painting, ancient setting, warm golden light, detailed"
NEG="cartoon, anime, 3d render, low quality, blurry, watermark, text, deformed hands, extra fingers, extra limbs, distorted face, modern clothes, modern hat, jesus, nude, armor, weapons"
pipe=StableDiffusionXLPipeline.from_single_file(g.MODEL,torch_dtype=torch.float16,use_safetensors=True,variant="fp16")
pipe.enable_attention_slicing(); pipe.enable_model_cpu_offload(); pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
pipe.set_progress_bar_config(disable=True)
def sheet(o,n,rows,count):
    tw,th=(260,380) if o=='v' else (420,240)
    im=Image.new('RGB',(tw*count,th*len(rows)),(0,0,0)); d=ImageDraw.Draw(im)
    for r,key in enumerate(rows):
        for s in range(count):
            p=os.path.join(D,'cand','%s_%s_%d.png'%(o,key,s))
            if os.path.exists(p): im.paste(Image.open(p).resize((tw,th)),(s*tw,r*th))
            d.rectangle([s*tw,r*th,s*tw+90,r*th+18],fill=(0,0,0)); d.text((s*tw+4,r*th+3),'%d%s #%d'%(n,key,s),fill=(255,255,0))
    im.save(os.path.join(D,'sheets','%s_%02d.jpg'%(o,n)),quality=82)
for o,(w,h),count in (('v',(832,1216),3),('h',(1344,768),2)):
    for n in range(1,14):
        rows=[]
        for b,key,_,prompt in S:
            if b!=n: continue
            name=key if key.startswith('s4') else '%02d%s'%(b,key)
            if o=='v' and key.startswith('s4'): continue
            rows.append(name)
            for s in range(count):
                out=os.path.join(D,'cand','%s_%s_%d.png'%(o,name,s))
                if os.path.exists(out): continue
                pipe(prompt=prompt+STY,negative_prompt=NEG,num_inference_steps=28,guidance_scale=7,width=w,height=h,
                     generator=torch.Generator("cpu").manual_seed(311+b*1009+s*97+len(key))).images[0].save(out)
                print('ok',o,name,s,flush=True)
        sheet(o,n,rows,count)
        print('FOLHA',o,n,flush=True)
print('DONE',flush=True)
