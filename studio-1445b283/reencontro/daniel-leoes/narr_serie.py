# -*- coding: utf-8 -*-
"""Narracao de uma serie via Gemini TTS (voz Umbriel), mesmo tratamento de voz da casa.
Uso: python -I narr_serie.py PASTA_DA_HISTORIA   (le PASTA/blocos.json; gera PASTA/voz/vNN.mp3)"""
import os, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import tts_gemini
VOICE = "Umbriel"
ATEMPO = "1.18"
STYLE = ("Leia em portugues do Brasil com voz masculina grave, de homem mais velho, narrador de Biblia: "
         "voz quente, rouca de idade, intima, como um avo contando uma historia serio e comovido. "
         "Ritmo agil e empolgado, pausas curtas nas virgulas, entradas rapidas, sem tom de propaganda. "
         "Nao leia estas instrucoes em voz alta. Leia apenas o texto a seguir:")
GRAVE = ("rubberband=pitch=0.935:formant=shifted:transients=crisp,"
         "highpass=f=62,equalizer=f=95:t=q:w=1.0:g=3.0,equalizer=f=220:t=q:w=1.2:g=1.2,"
         "equalizer=f=3200:t=q:w=1.5:g=-1.5,deesser=i=0.4,"
         "acompressor=threshold=-22dB:ratio=3:attack=10:release=200,loudnorm=I=-15.5:TP=-1.5:LRA=9")
folder = sys.argv[1]
blocos = json.load(open(os.path.join(folder, "blocos.json"), encoding="utf8"))
os.makedirs(os.path.join(folder, "voz"), exist_ok=True)
os.makedirs(os.path.join(folder, "voz_raw"), exist_ok=True)
for i, (txt, ref, title) in enumerate(blocos, 1):
    raw = os.path.join(folder, "voz_raw", "v%02d_raw.mp3" % i)
    out = os.path.join(folder, "voz", "v%02d.mp3" % i)
    if not os.path.exists(raw):
        tts_gemini.synth(txt, raw, voice=VOICE, style=STYLE)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", "atempo=%s,%s" % (ATEMPO, GRAVE),
                    "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k", out], check=True)
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
                       capture_output=True, text=True).stdout.strip()
    print("v%02d" % i, d, flush=True)
print("DONE", flush=True)
