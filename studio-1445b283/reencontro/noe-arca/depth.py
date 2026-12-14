import os,sys
for k in list(os.environ):
    if k.startswith(('HF_','HUGGING','TORCH','XDG')) and 'TOKEN' not in k: os.environ[k]=os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'; os.environ['HF_HUB_DISABLE_XET']='1'
import numpy as np
from PIL import Image
from transformers import pipeline
D=os.path.dirname(os.path.abspath(__file__)); os.makedirs(D+r"\depth",exist_ok=True)
p=pipeline('depth-estimation',model='depth-anything/Depth-Anything-V2-Small-hf',device='cpu')
for n in sys.argv[1:]:
    d=np.array(p(Image.open(D+r"\img\%s.png"%n))['depth']).astype(np.float32)
    d=(d-d.min())/(d.max()-d.min()+1e-6)
    np.save(D+r"\depth\%s.npy"%n,d); print(n,flush=True)
