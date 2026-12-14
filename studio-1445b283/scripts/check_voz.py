# -*- coding: utf-8 -*-
import os,re,json,difflib,sys,glob,subprocess
import numpy as np
FF=r"C:\Users\João\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe"
def load(f):
    raw=subprocess.run([FF,"-v","error","-i",f,"-f","s16le","-ac","1","-ar","16000","-"],capture_output=True,check=True).stdout
    return np.frombuffer(raw,dtype=np.int16).astype(np.float32)/32768.0
HERE=r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas"
sys.path.insert(0, HERE)
from faster_whisper import WhisperModel
sys.path.insert(0, r"D:\agentes\os-xilas\shared\imagens\scripts")
def norm(s):
    s=s.lower()
    s=re.sub(r"[^\w\s]"," ",s)
    return s.split()
SER=r"D:\agentes\os-xilas\shared\jonas-serie"
def parse(n):
    cenas=[]
    for line in open(os.path.join(SER,f"parte{n}.md"),encoding="utf-8"):
        if not line.startswith("|") or re.match(r"^\|\s*-",line) or "nº" in line: continue
        c=[x.strip() for x in line.strip().strip("|").split("|")]
        if len(c)>=5 and c[0].isdigit(): cenas.append({"n":int(c[0]),"frase":c[1]})
    return cenas
m=WhisperModel("base",device="cpu",compute_type="int8",download_root=r"D:\agentes\os-xilas\shared\whisper")
parts=[int(x) for x in sys.argv[1].split(",")]
for n in parts:
    print("== parte",n)
    for c in parse(n):
        f=os.path.join(HERE,f"p{n}","voz",f"cena{c['n']:02d}.mp3")
        if not os.path.exists(f):
            print("cena",c['n'],"MISSING"); continue
        segs,_=m.transcribe(load(f),language="pt")
        tr=" ".join(s.text.strip() for s in segs)
        a,b=norm(c['frase']),norm(tr)
        r=difflib.SequenceMatcher(None,a,b).ratio()
        print(json.dumps({"parte":n,"cena":c['n'],"ratio":round(r,3),"roteiro":c['frase'],"lido":tr},ensure_ascii=False))
