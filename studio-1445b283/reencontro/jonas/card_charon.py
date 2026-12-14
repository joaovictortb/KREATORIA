# -*- coding: utf-8 -*-
import sys, os, time, importlib.util
R = r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas"
spec = importlib.util.spec_from_file_location("tts_gemini", r"D:\agentes\os-xilas\shared\imagens\scripts\tts_gemini.py")
tg = importlib.util.module_from_spec(spec); spec.loader.exec_module(tg)
N = int(sys.argv[1])
out = os.path.join(R, f"p{N}", "voz", "cartao.mp3"); os.makedirs(os.path.dirname(out), exist_ok=True)
txt = f"Continua na parte {N+1}. Manda para quem precisa ouvir isso hoje. Comente amém."
for a in range(12):
    try:
        tg.synth(txt, out, voice="Charon"); print("ok card", N, flush=True); break
    except Exception as e:
        print("retry card", a, str(e)[:60], flush=True); time.sleep(40)
