# -*- coding: utf-8 -*-
"""Teste de vozes para narracao de Biblia (voz de senhor, avo, solene).
Gera um trecho curto por voz candidata, mede F0 e ritmo, e deixa os mp3 prontos.
Uso: python voz_teste.py <voz1> <voz2> ...
"""
import os, sys, subprocess, wave
import numpy as np
sys.path.insert(0, r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import tts_gemini

TEXTO = ("O Senhor é o meu pastor; nada me faltará. "
         "Ele me faz repousar em pastos verdejantes; guia-me mansamente a águas tranquilas.")

STYLE = ('Leia em portugues do Brasil com voz masculina de um homem maduro, de uns 60 anos, '
         'avô que le a Biblia para a familia: grave, quente e solene, ritmo calmo e natural, '
         'pausas curtas nas virgulas, diccao muito limpa, sem pressa e sem tom de propaganda. '
         'Nao leia estas instrucoes em voz alta. Leia apenas o texto a seguir:')

OUT = r"C:\Users\João\agentes\os-xilas\maestro-7b25decf\voz_teste"
os.makedirs(OUT, exist_ok=True)


def f0_rate(mp3):
    """F0 mediano (Hz) e palavras/min por autocorrelacao simples + duracao."""
    wav = mp3 + '_m.wav'
    subprocess.run(['ffmpeg', '-y', '-i', mp3, '-ac', '1', '-ar', '16000', wav],
                   capture_output=True, check=True)
    with wave.open(wav) as w:
        sr = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    os.remove(wav)
    dur = len(x) / sr
    win = int(0.04 * sr); hop = int(0.02 * sr)
    f0s = []
    for i in range(0, len(x) - win, hop):
        f = x[i:i + win]
        if np.sqrt(np.mean(f ** 2)) < 0.02:
            continue
        f = f - f.mean()
        ac = np.correlate(f, f, 'full')[win - 1:]
        lo, hi = int(sr / 300), int(sr / 60)      # 60-300 Hz
        seg = ac[lo:hi]
        if not len(seg):
            continue
        lag = lo + int(np.argmax(seg))
        if ac[lag] > 0.3 * ac[0]:
            f0s.append(sr / lag)
    f0 = float(np.median(f0s)) if f0s else 0.0
    return f0, dur


def main():
    voices = sys.argv[1:] or ['Gacrux']
    print('%-14s %-7s %-7s %s' % ('voz', 'F0 Hz', 'dur s', 'mp3'))
    for v in voices:
        mp3 = os.path.join(OUT, 'teste_%s.mp3' % v)
        if not os.path.exists(mp3):
            tts_gemini.synth(TEXTO, mp3, voice=v, style=STYLE)
        f0, d = f0_rate(mp3)
        print('%-14s %-7.0f %-7.1f %s' % (v, f0, d, mp3))


if __name__ == '__main__':
    main()
