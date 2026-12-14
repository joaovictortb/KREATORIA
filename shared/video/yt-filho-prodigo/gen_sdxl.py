
import os,json,time,torch,sys
from diffusers import StableDiffusionXLPipeline
D=r"C:\Users\João\agentes\os-xilas\shared\video\yt-filho-prodigo"
J=json.load(open(D+r"\cenas.json",encoding="utf8"))
sys.path.insert(0,r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import gerar_imagem_sdxl as g
pipe=StableDiffusionXLPipeline.from_single_file(g.MODEL,torch_dtype=torch.float16,use_safetensors=True,variant="fp16")
pipe.enable_attention_slicing(); pipe.enable_model_cpu_offload()
pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
pipe.set_progress_bar_config(disable=True)
STY="19th century wood engraving in the style of Gustave Dore Bible illustration, fine crosshatching, dramatic chiaroscuro, sepia parchment tones, wide cinematic composition, ancient Judea, figures seen from behind or far away, "
NEG=g.NEGATIVO+", face closeup, halo, jesus, text, caption"
for i,p in enumerate(J["cenas"],1):
    out=D+r"\img\c%02d.png"%i
    if os.path.exists(out): continue
    gen=torch.Generator(device="cuda").manual_seed(700+i)
    img=pipe(prompt=STY+p,negative_prompt=NEG,num_inference_steps=28,guidance_scale=6,width=1344,height=768,generator=gen).images[0]
    img.save(out); print("ok",i,flush=True)
print("DONE",flush=True)
