# -*- coding: utf-8 -*-
"""Amostras de voz mais grave (voz de senhor) processando o mp3 do Charon sem gastar cota de TTS.
Gera 3 variantes do mesmo bloco + o atual como controle, mede F0 e duracao.
"""
import os, subprocess, wave, numpy as np

VOZ = r"C:\Users\João\agentes\os-xilas\shared\imagens\_voz_gemini\ter_b2_Charon_t115.mp3"
OUT = r"C:\Users\João\agentes\os-xilas\maestro-7b25decf\voz_teste"
os.makedirs(OUT, exist_ok=True)


def f0_rate(mp3):
    wav = mp3 + "_m.wav"
    subprocess.run(["ffmpeg", "-y", "-i", mp3, "-ac", "1", "-ar", "16000", wav], capture_output=True, check=True)
    with wave.open(wav) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    os.remove(wav)
    dur = len(x) / sr; win = int(0.04 * sr); hop = int(0.02 * sr); f0s = []
    for i in range(0, len(x) - win, hop):
        f = x[i:i + win]
        if np.sqrt(np.mean(f ** 2)) < 0.02: continue
        f = f - f.mean(); ac = np.correlate(f, f, "full")[win - 1:]
        lo, hi = int(sr / 300), int(sr / 60); seg = ac[lo:hi]
        if not len(seg): continue
        lag = lo + int(np.argmax(seg))
        if ac[lag] > 0.3 * ac[0]: f0s.append(sr / lag)
    return (float(np.median(f0s)) if f0s else 0.0), dur


WARM = ("highpass=f=65,"
        "equalizer=f=95:t=q:w=1.0:g=3.0,"
        "equalizer=f=220:t=q:w=1.2:g=1.0,"
        "equalizer=f=3200:t=q:w=1.5:g=-1.5,"
        "acompressor=threshold=-22dB:ratio=3:attack=10:release=200,"
        "loudnorm=I=-16:TP=-1.5:LRA=9")

VAR = [
    ("atual", None),
    ("grave15", "rubberband=pitch=0.914:formant=shifted:transients=crisp," + WARM),
    ("grave25", "rubberband=pitch=0.866:formant=shifted," + WARM),
    ("grave25sala", "rubberband=pitch=0.866:formant=shifted,"
                    "aecho=0.9:0.75:28:0.12," + WARM),
]

print("variante      F0     dur")
for name, af in VAR:
    out = os.path.join(OUT, "amostra_%s.mp3" % name)
    if af is None:
        subprocess.run(["ffmpeg", "-y", "-i", VOZ, "-af", WARM, "-c:a", "libmp3lame", "-b:a", "192k", out],
                       capture_output=True, check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-i", VOZ, "-af", af, "-c:a", "libmp3lame", "-b:a", "192k", out],
                       capture_output=True, check=True)
    f0, d = f0_rate(out)
    print("%-12s %5.0f  %5.1f" % (name, f0, d))
