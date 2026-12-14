# -*- coding: utf-8 -*-
import sys, os, time, importlib.util, urllib.error, subprocess, json
R = r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas"
sys.path.insert(0, R)
from parse_parte import parse
spec = importlib.util.spec_from_file_location("tts_gemini", r"D:\agentes\os-xilas\shared\imagens\scripts\tts_gemini.py")
tg = importlib.util.module_from_spec(spec); spec.loader.exec_module(tg)
jobs = [tuple(int(x) for x in j.split(":")) for j in sys.argv[1].split(",")]
for part, scene in jobs:
    frase = [c for c in parse(part) if c["n"] == scene][0]["frase"]
    out = os.path.join(R, f"p{part}", "voz", f"cena{scene:02d}.mp3")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for attempt in range(10):
        try:
            tg.synth(frase, out, voice="Charon")
            print("OK", part, scene, flush=True); break
        except Exception as e:
            print("retry", part, scene, attempt, str(e)[:80], flush=True)
            time.sleep(45)
    else:
        print("FAIL", part, scene, flush=True)
