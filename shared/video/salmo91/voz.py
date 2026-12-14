# -*- coding: utf-8 -*-
"""Narracao (Gemini TTS, voz Charon, a "voz 13" do Jose): grava cada bloco, corta a leitura da instrucao,
acelera 1.08x e REMOVE o estalo de chiado que o modelo poe no fim de cada audio. Gera voz/vNN.mp3 e asr.json."""
import os, sys, json, re, subprocess, time
from difflib import SequenceMatcher
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
for k in list(os.environ):
    if k.startswith(('HF_', 'HUGGING', 'TORCH', 'XDG')) and 'TOKEN' not in k:
        os.environ[k] = os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
os.environ['HF_HUB_DISABLE_XET'] = '1'
sys.path.insert(0, r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import tts_gemini as t
from faster_whisper import WhisperModel

D = os.path.dirname(os.path.abspath(__file__))
for d in ('voz', 'voz_raw'):
    os.makedirs(os.path.join(D, d), exist_ok=True)
STY = ('Narre em portugues do Brasil como um senhor contador de historias biblicas: voz masculina grave, madura e muito humana, '
       'emocionada e envolvente, com respiracao natural e intencao em cada frase, ritmo vivo sem arrastar, pausas curtas. '
       'Leia apenas o texto a seguir:')
MODELS = ['gemini-3.8-flash-tts', 'gemini-3.1-flash-tts-preview', 'gemini-3.8-flash-lite-tts']
SR = 24000
B = json.load(open(os.path.join(D, 'blocos.json'), encoding='utf8'))
norm = lambda w: re.sub(r'\W+', '', w.lower())


def pcm(path):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                                        capture_output=True, check=True).stdout, np.float32)


def db(a, step):
    return [20 * np.log10(np.sqrt((a[i:i + step] ** 2).mean()) + 1e-9) for i in range(0, len(a) - step + 1, step)]


def end_of_speech(a):
    """Segundo onde a fala acaba: corta o estalo (audio curto depois de um silencio, no fim) e o silencio."""
    step = SR // 100
    r = db(a, step)
    quiet, run = [], None            # silencios de 150 ms ou mais
    for i, v in enumerate(r + [0]):
        if v <= -45:
            run = i if run is None else run
        else:
            if run is not None and i - run >= 15:
                quiet.append((run, i))
            run = None
    if r[-1] <= -45:
        quiet.append((run if run is not None else len(r), len(r)))
    end = len(r)
    # o estalo (um ou dois pedacos de ruido) e tudo o que vem depois do ultimo silencio, se for curto
    while quiet and end - quiet[-1][1] <= 45:
        end = quiet.pop()[0]
    return min(len(a) / SR, end * step / SR + 0.08)


whisper = WhisperModel('base', device='cpu', compute_type='int8')


def words(path):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'],
                                     capture_output=True).stdout, np.float32)
    s, _ = whisper.transcribe(a, language='pt', word_timestamps=True)
    return [(w.word.strip(), w.start, w.end) for x in s for w in x.words]


mi = 0
for n, b in enumerate(B, 1):
    raw = os.path.join(D, 'voz_raw', 'v%02d.mp3' % n)
    while not os.path.exists(raw) and mi < len(MODELS):
        t.MODEL = MODELS[mi]
        for attempt in range(2):
            try:
                t.synth(b[0], raw, voice='Charon', style=STY)
                print('gravado', n, MODELS[mi], flush=True)
                break
            except Exception as e:
                print('erro', n, MODELS[mi], str(e)[:90], flush=True)
                if attempt == 0:
                    time.sleep(40)
        else:
            mi += 1
    if not os.path.exists(raw):
        sys.exit('sem cota de voz')

R = {}
for n, b in enumerate(B, 1):
    raw = os.path.join(D, 'voz_raw', 'v%02d.mp3' % n)
    out = os.path.join(D, 'voz', 'v%02d.mp3' % n)
    w = words(raw)
    first = [norm(x) for x in b[0].split()[:4]]
    heard = [norm(x[0]) for x in w]
    # onde o texto de verdade comeca (se a instrucao foi lida antes)
    k = max(range(len(heard)), key=lambda i: (round(SequenceMatcher(None, ' '.join(first), ' '.join(heard[i:i + 4])).ratio(), 2), -i))
    a = pcm(raw)
    end = end_of_speech(a)
    start = 0.0
    if k > 0:
        # o texto comeca logo depois da pausa que separa a instrucao: fim do ultimo silencio de 200 ms+
        r = db(a, SR // 100)
        run, ends = 0, []
        for i, v in enumerate(r):
            if v <= -40:
                run += 1
            else:
                if run >= 20:
                    ends.append(i * 0.01)
                run = 0
        before = [e for e in ends if w[k][1] - 1.5 <= e <= w[k][1] + 0.35]
        start = max(0, before[-1] - 0.06) if before else max(0, w[k][1] - 0.25)
        print(n, 'palavra em %.2f, pausas' % w[k][1], ['%.2f' % e for e in ends[-12:] if e < w[k][1] + 2])
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '%.3f' % start, '-t', '%.3f' % (end - start), '-i', raw,
                    '-af', 'atempo=1.15,afade=t=in:d=0.03,areverse,afade=t=in:d=0.06,areverse', '-b:a', '192k', out], check=True)
    R[str(n)] = words(out)
    print(n, 'corte ini %.2f fim %.2f ->' % (start, end), ' '.join(x[0] for x in R[str(n)]), flush=True)
    json.dump(R, open(os.path.join(D, 'asr.json'), 'w', encoding='utf8'), ensure_ascii=False)
print('DONE')
