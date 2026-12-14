# -*- coding: utf-8 -*-
"""Sonda de quota/qualidade do Gemini TTS: tenta o modelo pro e mede F0 das vozes.
Uso: python voz_probe.py [model] [voz ...]
"""
import os, sys, json, base64, subprocess, wave, urllib.request
import numpy as np

MODEL = sys.argv[1] if len(sys.argv) > 1 else 'gemini-2.5-pro-preview-tts'
VOICES = sys.argv[2:] or ['Gacrux']
KEY = os.environ.get('GOOGLE_IMAGE_KEY')
OUT = r"C:\Users\João\agentes\os-xilas\maestro-7b25decf\voz_teste"
os.makedirs(OUT, exist_ok=True)

TEXTO = ("O Senhor e o meu pastor; nada me faltara. "
         "Ele me faz repousar em pastos verdejantes; guia-me mansamente a aguas tranquilas.")
STYLE = ('Leia em portugues do Brasil com voz masculina de um homem maduro, de uns 60 anos, '
         'avo que le a Biblia para a familia: grave, quente e solene, ritmo calmo e natural, '
         'pausas curtas nas virgulas, diccao muito limpa, sem pressa e sem tom de propaganda. '
         'Nao leia estas instrucoes em voz alta. Leia apenas o texto a seguir:')


def f0_rate(mp3):
    wav = mp3 + '_m.wav'
    subprocess.run(['ffmpeg', '-y', '-i', mp3, '-ac', '1', '-ar', '16000', wav],
                   capture_output=True, check=True)
    with wave.open(wav) as w:
        sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    os.remove(wav)
    dur = len(x) / sr; win = int(0.04 * sr); hop = int(0.02 * sr); f0s = []
    for i in range(0, len(x) - win, hop):
        f = x[i:i + win]
        if np.sqrt(np.mean(f ** 2)) < 0.02: continue
        f = f - f.mean(); ac = np.correlate(f, f, 'full')[win - 1:]
        lo, hi = int(sr / 300), int(sr / 60); seg = ac[lo:hi]
        if not len(seg): continue
        lag = lo + int(np.argmax(seg))
        if ac[lag] > 0.3 * ac[0]: f0s.append(sr / lag)
    return (float(np.median(f0s)) if f0s else 0.0), dur


def synth(text, out_mp3, voice):
    url = 'https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s' % (MODEL, KEY)
    body = {'contents': [{'role': 'user', 'parts': [{'text': STYLE + '\n\n' + text}]}],
            'generationConfig': {'responseModalities': ['AUDIO'],
                                 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}}
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    try:
        d = json.loads(urllib.request.urlopen(req, timeout=240).read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')[:600]
        print('HTTP %s %s' % (e.code, body.replace('\n', ' ')))
        return False
    part = d['candidates'][0]['content']['parts'][0]['inlineData']
    pcm = base64.b64decode(part['data']); rate = 24000
    for c in part['mimeType'].split(';'):
        if 'rate=' in c: rate = int(c.split('rate=')[1])
    wav = out_mp3 + '.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    af = ('highpass=f=70,lowpass=f=12000,equalizer=f=110:t=q:w=1.0:g=2.5,'
          'equalizer=f=2800:t=q:w=1.6:g=1.5,acompressor=threshold=-24dB:ratio=3:attack=8:release=180,'
          'loudnorm=I=-16:TP=-1.5:LRA=9')
    subprocess.run(['ffmpeg', '-y', '-i', wav, '-af', af, '-c:a', 'libmp3lame', '-b:a', '192k', out_mp3],
                   capture_output=True, check=True)
    os.remove(wav); return True


print('%-12s %-28s %-6s %-6s %s' % ('voz', 'modelo', 'F0', 'dur', 'ok'))
for v in VOICES:
    mp3 = os.path.join(OUT, 'teste_%s_%s.mp3' % (v, MODEL.split('-')[2]))
    if os.path.exists(mp3):
        f0, d = f0_rate(mp3); print('%-12s %-28s %-6.0f %-6.1f cache' % (v, MODEL, f0, d)); continue
    ok = synth(TEXTO, mp3, v)
    if ok:
        f0, d = f0_rate(mp3); print('%-12s %-28s %-6.0f %-6.1f novo' % (v, MODEL, f0, d))
    else:
        print('%-12s %-28s FALHOU' % (v, MODEL))

# baseline: Charon do cache (sem atempo)
base = r"C:\Users\João\agentes\os-xilas\shared\imagens\_voz_gemini\sex_b2_Charon.mp3"
if os.path.exists(base):
    f0, d = f0_rate(base); print('%-12s %-28s %-6.0f %-6.1f cache-atual' % ('Charon', 'flash (atual)', f0, d))
