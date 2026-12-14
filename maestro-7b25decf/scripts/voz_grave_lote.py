# -*- coding: utf-8 -*-
"""Gera o conjunto de narracao mais grave (voz de senhor) a partir dos mp3 do Charon, sem gastar cota de TTS.
Le _voz_gemini/*_t115.mp3 e grava _voz_gemini/grave/<nome>_grave.mp3
"""
import os, glob, subprocess, wave, numpy as np

SRC = r"C:\Users\João\agentes\os-xilas\shared\imagens\_voz_gemini"
DST = os.path.join(SRC, "grave")
os.makedirs(DST, exist_ok=True)

AF = ("rubberband=pitch=0.914:formant=shifted:transients=crisp,"
      "highpass=f=65,"
      "equalizer=f=95:t=q:w=1.0:g=3.0,"
      "equalizer=f=220:t=q:w=1.2:g=1.0,"
      "equalizer=f=3200:t=q:w=1.5:g=-1.5,"
      "acompressor=threshold=-22dB:ratio=3:attack=10:release=200,"
      "loudnorm=I=-16:TP=-1.5:LRA=9")


def f0(mp3):
    wav = mp3 + "_m.wav"
    subprocess.run(["ffmpeg", "-y", "-i", mp3, "-ac", "1", "-ar", "16000", wav], capture_output=True, check=True)
    with wave.open(wav) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    os.remove(wav)
    win = int(0.04 * sr); hop = int(0.02 * sr); f = []
    for i in range(0, len(x) - win, hop):
        b = x[i:i + win]
        if np.sqrt(np.mean(b ** 2)) < 0.02: continue
        b = b - b.mean(); ac = np.correlate(b, b, "full")[win - 1:]
        lo, hi = int(sr / 300), int(sr / 60); seg = ac[lo:hi]
        if not len(seg): continue
        lag = lo + int(np.argmax(seg))
        if ac[lag] > 0.3 * ac[0]: f.append(sr / lag)
    return float(np.median(f)) if f else 0.0, len(x) / sr


print("arquivo                      F0  dur")
for p in sorted(glob.glob(os.path.join(SRC, "*_t115.mp3"))):
    name = os.path.basename(p).replace("_t115.mp3", "")
    out = os.path.join(DST, name + "_grave.mp3")
    subprocess.run(["ffmpeg", "-y", "-i", p, "-af", AF, "-c:a", "libmp3lame", "-b:a", "192k", out],
                   capture_output=True, check=True)
    a, d = f0(out)
    print("%-26s %4.0f %5.1f" % (name, a, d))
print("DEST", DST)
