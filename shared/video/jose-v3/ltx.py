import os,sys,json,gc,torch,time
for k in list(os.environ):
    if k.startswith(('HF_','HUGGING','TORCH','XDG')) and 'TOKEN' not in k: os.environ[k]=os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from PIL import Image
from safetensors.torch import load_file
from transformers import T5EncoderModel,T5Config,T5TokenizerFast,AutoTokenizer
from accelerate import init_empty_weights
from diffusers import LTXConditionPipeline
from diffusers.utils import export_to_video
M=r"D:\models\ltx"; D=os.path.dirname(os.path.abspath(__file__)); os.makedirs(D+r"\clips",exist_ok=True)
# jobs: [[nome_imagem, prompt], ...]
J=json.load(open(sys.argv[1],encoding='utf8'))
tok=AutoTokenizer.from_pretrained(M+r"\tokenizer")
cfg=T5Config.from_json_file(M+r"\text_encoder\config.json")
with init_empty_weights(include_buffers=False): te=T5EncoderModel(cfg)
sd=load_file(M+r"\t5xxl_fp8_e4m3fn.safetensors")
sd={k:(v.to(torch.bfloat16) if v.is_floating_point() else v) for k,v in sd.items() if k!='spiece_model'}
sd.setdefault('encoder.embed_tokens.weight',sd.get('shared.weight'))
r=te.load_state_dict(sd,strict=False,assign=True); print('t5 missing',r.missing_keys[:3],flush=True)
te.to(torch.bfloat16).eval()
NEG="worst quality, inconsistent motion, blurry, jittery, distorted, morphing, deformed, text, watermark"
def enc(t):
    x=tok(t,padding='max_length',max_length=128,truncation=True,return_tensors='pt')
    with torch.no_grad(): e=te(x.input_ids)[0]
    return e, x.attention_mask
E=[enc(p) for _,p in J]; del te,sd; gc.collect()
print('texto ok',flush=True)
pipe=LTXConditionPipeline.from_single_file(M+r"\ltxv-2b-0.9.8-distilled-fp8.safetensors",text_encoder=None,tokenizer=tok,torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload(); pipe.vae.enable_tiling()
for (name,prompt),(e,m) in zip(J,E):
    out=D+r"\clips\%s.mp4"%name
    if os.path.exists(out): continue
    t=time.time()
    w,h=(512,896) if name[0]=='v' else (896,512)
    im=Image.open(D+r"\img\%s.png"%name).convert('RGB')
    s=max(w/im.width,h/im.height); im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    l=(im.width-w)//2; tp=(im.height-h)//2; im=im.crop((l,tp,l+w,tp+h))
    fr=pipe(image=im,prompt_embeds=e.to('cuda'),prompt_attention_mask=m.to('cuda'),width=w,height=h,num_frames=97,frame_rate=24,
        timesteps=[1000,993.7,987.5,981.25,975,909.4,725,421.9],guidance_scale=1.0,decode_timestep=0.05,decode_noise_scale=0.025,
        generator=torch.Generator('cpu').manual_seed(7)).frames[0]
    export_to_video(fr,out,fps=24,quality=9); print('ok',name,round(time.time()-t),'s',flush=True)
print('DONE',flush=True)
