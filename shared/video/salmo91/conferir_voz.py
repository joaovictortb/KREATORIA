# confere cada narracao final: transcricao com modelo melhor e ruido no fim
import os, sys, subprocess
import numpy as np
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
for k in list(os.environ):
    if k.startswith(('HF_', 'HUGGING', 'TORCH', 'XDG')) and 'TOKEN' not in k:
        os.environ[k] = os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN'] = '1'
os.environ['HF_HUB_DISABLE_XET'] = '1'
from faster_whisper import WhisperModel
D = os.path.dirname(os.path.abspath(__file__))
m = WhisperModel('small', device='cpu', compute_type='int8')
for n in range(1, 10):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(D, 'voz', 'v%02d.mp3' % n), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'],
                                     capture_output=True, check=True).stdout, np.float32)
    s, _ = m.transcribe(a, language='pt')
    step = 800
    tail = []
    for i in range(len(a) - 6 * step, len(a), step):
        x = a[i:i + step]
        sp = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2 + 1e-12
        tail.append('%d/%.2f' % (20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9), np.exp(np.log(sp).mean()) / sp.mean()))
    print(n, '%.2fs' % (len(a) / 16000), ' '.join(x.text.strip() for x in s), '| fim', ' '.join(tail))
