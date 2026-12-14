# -*- coding: utf-8 -*-
"""Narracao em blocos (Charon, atempo 1.18 + GRAVE), igual ao Rute v7 / Filho prodigo.
Uso: python build_voz_generico.py config.json   (config: {"out": pasta, "blocos": [[nome, texto], ...]})"""
import os, sys, json, subprocess
sys.path.insert(0, r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import tts_gemini

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = cfg["out"]
os.makedirs(OUT, exist_ok=True)
BLOCOS = cfg["blocos"]

STYLE = ("Leia em portugues do Brasil com voz masculina grave, de homem mais velho, narrador de Biblia: "
         "voz quente, rouca de idade, intima, como um avo contando uma historia serio e comovido. "
         "Ritmo calmo, pausas curtas e naturais nas virgulas e nos pontos, diccao clara, sem pressa, "
         "sem tom de propaganda e sem exagero dramatico. Nao leia estas instrucoes em voz alta. "
         "Leia apenas o texto a seguir:")
ATEMPO = "1.18"
GRAVE = ("rubberband=pitch=0.935:formant=shifted:transients=crisp,"
         "highpass=f=62,"
         "equalizer=f=95:t=q:w=1.0:g=3.0,"
         "equalizer=f=220:t=q:w=1.2:g=1.2,"
         "equalizer=f=3200:t=q:w=1.5:g=-1.5,"
         "deesser=i=0.4,"
         "acompressor=threshold=-22dB:ratio=3:attack=10:release=200,"
         "loudnorm=I=-15.5:TP=-1.5:LRA=9")

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())

res = {}
for name, txt in BLOCOS:
    raw = os.path.join(OUT, name + "_raw.mp3")
    proc = os.path.join(OUT, name + ".wav")
    if os.path.exists(proc) and 0.5 < dur(proc) < 30:
        print(name, "ja existe, pulando", flush=True)
    else:
        tts_gemini.synth(txt, raw, voice="Charon", style=STYLE)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                        "atempo=%s,%s" % (ATEMPO, GRAVE), "-ar", "44100", "-ac", "2", proc], check=True)
        print(name, "ok", flush=True)
    res[name] = round(dur(proc), 3)

json.dump(res, open(os.path.join(OUT, "_durations.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
print("TOTAL FALA: %.2fs" % sum(res.values()))
