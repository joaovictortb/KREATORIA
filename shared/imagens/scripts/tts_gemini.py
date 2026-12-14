# -*- coding: utf-8 -*-
"""Narracao realista para os Reels do @reencontroemfamilia via Gemini TTS (modelo gemini-2.5-flash-preview-tts).
Le GOOGLE_IMAGE_KEY do ambiente. Sem pitch artificial: a voz ja e grave e natural."""
import array, os, base64, json, subprocess, struct, urllib.request, wave

MODEL = 'gemini-2.5-flash-preview-tts'
STYLE = ('Leia em portugues do Brasil com voz masculina grave, madura, de narrador de Biblia: '
         'calorosa mas solene, ritmo calmo e natural, pausas curtas nas virgulas, sem pressa e sem tom de propaganda. '
         'Nao leia estas instrucoes em voz alta. Leia apenas o texto a seguir:')


def cortar_estalo_final(pcm, rate):
    """Tira o chiado ("TV fora do ar") que aparece depois de um silencio no fim do audio."""
    a = array.array('h', pcm[:len(pcm) // 2 * 2])
    step = rate // 100
    loud = [sum(x * x for x in a[i:i + step]) / step > (32768 * 0.0056) ** 2   # acima de -45 dB
            for i in range(0, len(a) - step + 1, step)]
    quiet, run = [], None            # silencios de 150 ms ou mais
    for i, v in enumerate(loud + [True]):
        if not v:
            run = i if run is None else run
        else:
            if run is not None and (i - run >= 15 or i == len(loud)):
                quiet.append((run, i))
            run = None
    end = len(loud)
    # o estalo e tudo o que vem depois do ultimo silencio, se for curto
    while quiet and end - quiet[-1][1] <= 45:
        end = quiet.pop()[0]
    return pcm[:(end * step + int(rate * 0.08)) * 2]


def synth(text, out_mp3, voice='Charon', style=STYLE, key=None):
    key = key or os.environ.get('GOOGLE_IMAGE_KEY')
    if not key:
        raise RuntimeError('GOOGLE_IMAGE_KEY ausente')
    url = 'https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent?key=%s' % (MODEL, key)
    body = {
        'contents': [{'role': 'user', 'parts': [{'text': style + '\n\n' + text}]}],
        'generationConfig': {
            'responseModalities': ['AUDIO'],
            'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}},
        },
    }
    req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    for attempt in range(3):
        try:
            d = json.loads(urllib.request.urlopen(req, timeout=180).read().decode('utf-8'))
            break
        except Exception as e:
            if attempt == 2:
                raise
            import time; time.sleep(3 * (attempt + 1))
    part = d['candidates'][0]['content']['parts'][0]['inlineData']
    pcm = base64.b64decode(part['data'])
    rate = 24000
    for chunk in part['mimeType'].split(';'):
        if 'rate=' in chunk:
            rate = int(chunk.split('rate=')[1])
    # se vier um WAV pronto, usa so o bloco de audio (cabecalho/metadados tocados como PCM viram chiado)
    if pcm[:4] == b'RIFF':
        i = 12
        while i + 8 <= len(pcm):
            size = struct.unpack('<I', pcm[i + 4:i + 8])[0]
            if pcm[i:i + 4] == b'data':
                pcm = pcm[i + 8:i + 8 + size]
                break
            i += 8 + size + (size & 1)
    pcm = cortar_estalo_final(pcm, rate)
    wav = out_mp3 + '.wav'
    with wave.open(wav, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(pcm)
    # limpeza/equalizacao leve + loudness uniforme + mp3
    af = ('highpass=f=70,lowpass=f=12000,'
          "equalizer=f=110:t=q:w=1.0:g=2.5,"
          "equalizer=f=2800:t=q:w=1.6:g=1.5,"
          'acompressor=threshold=-24dB:ratio=3:attack=8:release=180,'
          'loudnorm=I=-16:TP=-1.5:LRA=9')
    subprocess.run(['ffmpeg','-y','-i',wav,'-af',af,'-c:a','libmp3lame','-b:a','192k',out_mp3],
                   capture_output=True, check=True)
    os.remove(wav)
    return out_mp3
