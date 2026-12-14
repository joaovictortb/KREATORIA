import os,sys,torch
for k in list(os.environ):
    if k.startswith(('HF_','HUGGING','TORCH','XDG')) and 'TOKEN' not in k: os.environ[k]=os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
from PIL import Image, ImageDraw
D=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import gerar_imagem_sdxl as g
from diffusers import StableDiffusionXLPipeline

NEG="cartoon, anime, 3d render, low quality, blurry, watermark, text, deformed hands, extra fingers, extra limbs, distorted face, modern clothes, jesus, nude, armor, weapons"
R={
"02a":("portrait of an old white bearded father smiling at his 12 year old son, a boy with very short curly black hair, inside a tent","girl, woman, long hair"),
"02b":("a happy 12 year old boy with short hair wearing a magnificent long coat of rainbow stripes, his old white bearded father adjusting the coat on his shoulders, tent","girl, long hair, two old men"),
"03b":("wheat sheaves standing in a circle, all leaning inward and bowing toward one tall golden sheaf in the center, harvested field, glowing dream light","people, house, building"),
"03d":("a small 14 year old boy in a rainbow striped coat speaking to tall bearded men who frown down at him with crossed arms, desert camp","girl, buildings, columns"),
"04a":("angry bearded shepherds with furious faces surrounding a frightened beardless boy in a rainbow striped coat, dry desert field, dramatic sky","sheep, dog, smiling"),
"05a":("a torn empty striped robe stained with dark red blood, held up by two old trembling hands, close-up, dark tent","person wearing the robe, face"),
"05b":("old white bearded man screaming in grief, tears on his face, ripping open the front of his robe with both fists, dark tent","columns, palace, praying hands"),
"07b":("two strong egyptian guards gripping the arms of a young prisoner between them, dragging him into a dark dungeon doorway, torch light, close view","crowd"),
"09c":("terrible famine, dead black withered stalks, deeply cracked barren earth, a thin starving cow, empty basket, grey dusty sky","golden wheat, harvest, bundles"),
"09d":("close view of egyptian pharaoh with striped nemes headdress placing a large golden necklace around the neck of a young man in white linen","crowd"),
"10c":("a row of shepherds in robes bowing down flat, faces on the polished floor, before a young egyptian governor on a high golden throne, wide view","standing crowd, sitting in circle"),
"12a":("three frightened middle aged brothers with dark beards on their knees, heads bowed, hands clasped pleading, tearful, egyptian palace floor","old men, white beard, bench"),
"13c":("an ancient hebrew family in long biblical tunics and head veils walking hand in hand, seen from behind, toward a glorious sunrise over green hills","trousers, shirt, modern dress, fence"),
}

pipe=StableDiffusionXLPipeline.from_single_file(g.MODEL,torch_dtype=torch.float16,use_safetensors=True,variant="fp16")
pipe.enable_attention_slicing(); pipe.enable_model_cpu_offload(); pipe.vae.enable_slicing(); pipe.vae.enable_tiling()
pipe.set_progress_bar_config(disable=True)

keys=list(R)
for o,(w,h),count in (('v',(832,1216),5),('h',(1344,768),4)):
    tw,th=(220,322) if o=='v' else (336,192)
    for part in range(0,len(keys),5):
        rows=keys[part:part+5]
        im=Image.new('RGB',(tw*count,th*len(rows))); d=ImageDraw.Draw(im)
        for r,k in enumerate(rows):
            prompt,neg=R[k]
            for s in range(count):
                out=os.path.join(D,'cand','%s_%sr_%d.png'%(o,k,s))
                if not os.path.exists(out):
                    pipe(prompt=prompt+", cinematic classical oil painting, warm light",negative_prompt=neg+", "+NEG,
                         num_inference_steps=30,guidance_scale=8,width=w,height=h,
                         generator=torch.Generator("cpu").manual_seed(7001+int(k[:2])*331+s*53+ord(k[2]))).images[0].save(out)
                    print('ok',o,k,s,flush=True)
                im.paste(Image.open(out).resize((tw,th)),(s*tw,r*th))
                d.rectangle([s*tw,r*th,s*tw+70,r*th+16],fill=(0,0,0)); d.text((s*tw+4,r*th+2),'%s #%d'%(k,s),fill=(255,255,0))
        im.save(os.path.join(D,'sheets','r_%s_%d.jpg'%(o,part//5+1)),quality=82)
        print('FOLHA',o,part//5+1,flush=True)
print('DONE',flush=True)
