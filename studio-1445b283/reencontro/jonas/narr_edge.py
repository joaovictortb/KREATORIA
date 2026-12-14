# -*- coding: utf-8 -*-
"""Narração por cena com edge-tts (pt-BR-AntonioNeural, rate -5%, pitch -4Hz).
Gera pN/voz/cenaXX.mp3 e pN/tempos.json (duração de cada cena e tempo de cada palavra).
Uso: python narr_edge.py N"""
import sys, os, json, asyncio, re
import edge_tts
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_parte import parse
N = int(sys.argv[1]); HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, f"p{N}", "voz"); os.makedirs(OUT, exist_ok=True)
VOICE = "pt-BR-AntonioNeural"

async def one(texto, path):
    words = []
    c = edge_tts.Communicate(texto, VOICE, rate="-5%", pitch="-4Hz", boundary="WordBoundary")
    with open(path, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append({"w": ch["text"], "t": ch["offset"] / 1e7, "d": ch["duration"] / 1e7})
    return words

async def main():
    tempos = []
    for c in parse(N):
        p = os.path.join(OUT, f"cena{c['n']:02d}.mp3")
        words = await one(c["frase"], p)
        tempos.append({"n": c["n"], "frase": c["frase"], "palavras": words})
        print("cena", c["n"], len(words), "palavras", flush=True)
    json.dump(tempos, open(os.path.join(HERE, f"p{N}", "tempos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
asyncio.run(main())
print("ok")
