# -*- coding: utf-8 -*-
"""Narracao por cena com Gemini TTS, voz Charon (decisao do Joao Victor, 09/12).
Usa o synth() de shared/imagens/scripts/tts_gemini.py (le GOOGLE_IMAGE_KEY do ambiente).
Gera pN/voz/cenaXX.mp3 e pN/tempos.json (palavras com tempo estimado pelo tamanho de cada palavra,
porque a API nao devolve tempos por palavra).
Uso: python narr_charon.py N"""
import sys, os, json, subprocess, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from parse_parte import parse
spec = importlib.util.spec_from_file_location("tts_gemini", "C:/Users/João/agentes/os-xilas/shared/imagens/scripts/tts_gemini.py")
tg = importlib.util.module_from_spec(spec); spec.loader.exec_module(tg)

N = int(sys.argv[1])
OUT = os.path.join(HERE, f"p{N}", "voz"); os.makedirs(OUT, exist_ok=True)

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())

tempos = []
for c in parse(N):
    p = os.path.join(OUT, f"cena{c['n']:02d}.mp3")
    tg.synth(c["frase"], p, voice="Charon")
    d = dur(p)
    ws = c["frase"].split()
    total = sum(len(w) for w in ws) or 1
    t, palavras = 0.0, []
    for w in ws:
        wd = d * len(w) / total
        palavras.append({"w": w, "t": round(t, 3), "d": round(wd, 3)})
        t += wd
    tempos.append({"n": c["n"], "frase": c["frase"], "palavras": palavras})
    print("cena", c["n"], round(d, 2), "s", flush=True)
json.dump(tempos, open(os.path.join(HERE, f"p{N}", "tempos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok")
