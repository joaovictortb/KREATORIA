
import os,sys,json,subprocess
sys.path.insert(0,r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import tts_gemini
D=r"C:\Users\João\agentes\os-xilas\shared\video\yt-filho-prodigo"
N=json.load(open(D+r"\narr.json",encoding="utf8"))
os.makedirs(D+r"\voz",exist_ok=True)
for i,t in enumerate(N,1):
    out=D+r"\voz\v%02d.mp3"%i
    if os.path.exists(out): continue
    try:
        tts_gemini.synth(t,out,voice="Charon")
        print("ok",i,flush=True)
    except Exception as e:
        print("err",i,e,flush=True)
print("DONE",flush=True)
