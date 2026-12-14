# -*- coding: utf-8 -*-
"""Narracao dos 3 videos via Gemini TTS (tts_gemini.py), voz 13 = Umbriel, mesmo tratamento de voz da casa.
Uso (com GOOGLE_IMAGE_KEY no ambiente): py -I narr.py [video ...]
Saida: reencontro/work/<video>/<bloco>.wav  e  reencontro/work/<video>/durations.json"""
import os, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import tts_gemini
from textos import VIDEOS

VOICE = "Umbriel"          # voz 13 da lista de vozes do Gemini TTS (1-based; Charon = 3)
ATEMPO = "1.18"
STYLE = ("Leia em portugues do Brasil com voz masculina grave, de homem mais velho, narrador de Biblia: "
         "voz quente, rouca de idade, intima, como um avo contando uma historia serio e comovido. "
         "Ritmo agil e empolgado, pausas curtas nas virgulas, entradas rapidas, sem tom de propaganda. "
         "Nao leia estas instrucoes em voz alta. Leia apenas o texto a seguir:")
GRAVE = ("rubberband=pitch=0.935:formant=shifted:transients=crisp,"
         "highpass=f=62,equalizer=f=95:t=q:w=1.0:g=3.0,equalizer=f=220:t=q:w=1.2:g=1.2,"
         "equalizer=f=3200:t=q:w=1.5:g=-1.5,deesser=i=0.4,"
         "acompressor=threshold=-22dB:ratio=3:attack=10:release=200,loudnorm=I=-15.5:TP=-1.5:LRA=9")


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", p], capture_output=True, text=True)
    return float(r.stdout.strip())


def main(names):
    for name in names:
        v = VIDEOS[name]
        out = os.path.join(HERE, "work", name)
        os.makedirs(out, exist_ok=True)
        res = {}
        for bid, txt, _tela in v["blocos"]:
            raw = os.path.join(out, bid + "_raw.mp3")
            wav = os.path.join(out, bid + ".wav")
            if not (os.path.exists(wav) and 0.5 < dur(wav) < 40):
                tts_gemini.synth(txt, raw, voice=VOICE, style=STYLE)
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                                "atempo=%s,%s" % (ATEMPO, GRAVE), "-ar", "44100", "-ac", "2", wav], check=True)
            res[bid] = round(dur(wav), 3)
            print(name, bid, res[bid], flush=True)
        json.dump(res, open(os.path.join(out, "durations.json"), "w"), indent=1)
        print(name, "TOTAL %.2fs" % sum(res.values()), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(VIDEOS))
