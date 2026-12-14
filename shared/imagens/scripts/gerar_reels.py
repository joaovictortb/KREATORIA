# -*- coding: utf-8 -*-
"""Renderiza os Reels da semana 1: cenas + texto na tela + narracao + trilha suave."""
import os, sys, subprocess, wave, shutil
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visual_kit as vk, reel_kit as rk
from reel_data import REELS, VOZ_PADRAO

WORK = os.path.join(vk.OUT, '_reel_work')
os.makedirs(WORK, exist_ok=True)
FPS = 30


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    if r.returncode:
        raise RuntimeError((r.stderr or '')[-1500:])
    return r


def adur(p):
    r = subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def tts(text, voice, rate, pitch, out):
    import asyncio, edge_tts
    async def go():
        await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(out)
    asyncio.run(go())


def voce_slug(voice, pitch, rate):
    """Cache de audio inclui a voz: trocar de voz nunca reaproveita mp3 antigo."""
    raw = '%s_%s_%s' % (voice, pitch, rate)
    for c in '<>:"/\\|?*':
        raw = raw.replace(c, '_')
    return raw


def render_frame(blk, path):
    im = rk.scene(1080, 1920, **blk['scene'])
    im, info = rk.text_frame(im, blk['text'], band=(0.15, 0.58), ss=2, scrim=0.44)
    im = rk.chrome(im)
    im.save(path, 'PNG')
    return info


def pad_music(total, path):
    sr = 44100
    n = int((total + 0.3) * sr)
    t = np.arange(n) / sr
    chords = [[146.83,220.0,293.66,369.99],[110.0,164.81,220.0,277.18],
              [123.47,185.0,246.94,293.66],[98.0,146.83,196.0,246.94]]
    sig = np.zeros(n)
    seg = total / len(chords)
    for i, ch in enumerate(chords):
        s = i * seg
        e = min(total, (i + 1) * seg)
        win = np.clip((t - s) / 1.6, 0, 1) * np.clip((e + 0.7 - t) / 1.9, 0, 1)
        win = np.clip(win, 0, 1)
        for k, f in enumerate(ch):
            amp = 0.24 if k == 0 else 0.07
            sig += win * amp * (np.sin(2*np.pi*f*t) + 0.22*np.sin(2*np.pi*f*2*t + 0.7))
    sig += 0.05 * np.sin(2*np.pi*73.42*t) * np.clip(t/2, 0, 1)
    k = np.hanning(9); k /= k.sum()
    sig = np.convolve(sig, k, mode='same')
    sig *= 0.9 + 0.1*np.sin(2*np.pi*0.22*t)
    sig *= np.clip(t/1.2, 0, 1) * np.clip((total + 0.05 - t)/1.7, 0, 1)
    sig *= 0.16 / max(1e-9, np.abs(sig).max())
    st = np.stack([sig, np.roll(sig, int(0.011*sr))], 1)
    data = (np.clip(st, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(data.tobytes())


def build(key, R, rate, pitch=None, voice=None):
    pitch = pitch or R.get('pitch', VOZ_PADRAO['pitch'])
    voice = voice or R.get('voice', VOZ_PADRAO['voice'])
    blocks = R['blocks']
    frames = []
    for i, b in enumerate(blocks):
        fp = os.path.join(WORK, key + '_s%d.png' % i)
        if not os.path.exists(fp):
            render_frame(b, fp)
        frames.append(fp)
    auds = []
    for i, b in enumerate(blocks):
        ap = os.path.join(WORK, '%s_a%d_%s.mp3' % (key, i, voce_slug(voice, pitch, rate)))
        if not os.path.exists(ap):
            tts(b.get('narr_fix') or b['narr'], voice, rate, pitch, ap)
        auds.append(ap)
    ds = [adur(a) for a in auds]
    durs = [max(d + 0.9, min(b['plan'], d + 2.0)) for b, d in zip(blocks, ds)]
    return frames, auds, ds, durs


def segments(key, frames, durs):
    segs = []
    n = len(frames)
    for i, (fp, d) in enumerate(zip(frames, durs)):
        N = int(round(d * FPS))
        if i % 2 == 0:
            z = "zoompan=z='min(1+0.0011*on,1.13)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=%d:s=1080x1920:fps=%d" % (N, FPS)
        else:
            z = "zoompan=z='max(1.13-0.0011*on,1.0)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=%d:s=1080x1920:fps=%d" % (N, FPS)
        vf = 'scale=1620:2880,' + z + ',format=yuv420p'
        if i == 0:
            vf += ',fade=t=in:st=0:d=0.25'
        if i == n - 1:
            vf += ',fade=t=out:st=%.2f:d=0.45' % (d - 0.45)
        sp = os.path.join(WORK, '%s_seg%d.mp4' % (key, i))
        sh(['ffmpeg','-y','-loop','1','-framerate',str(FPS),'-i',fp,'-vf',vf,
            '-frames:v',str(N),'-c:v','libx264','-crf','17','-preset','medium','-pix_fmt','yuv420p',sp])
        segs.append(sp)
    lst = os.path.join(WORK, '%s_list.txt' % key)
    with open(lst, 'w', encoding='utf-8') as f:
        for s in segs:
            f.write("file '%s'\n" % s.replace('\\','/'))
    silent = os.path.join(WORK, '%s_silent.mp4' % key)
    sh(['ffmpeg','-y','-f','concat','-safe','0','-i',lst,'-c','copy',silent])
    return silent


def audio(key, auds, durs, total):
    music = os.path.join(WORK, '%s_pad.wav' % key)
    pad_music(total, music)
    cmd = ['ffmpeg','-y']
    for a in auds:
        cmd += ['-i', a]
    cmd += ['-i', music]
    fc = []
    t0 = 0.0
    for i, a in enumerate(auds):
        ms = int((t0 + 0.12) * 1000)
        fc.append('[%d:a]adelay=%d:all=1,volume=1.0[a%d]' % (i, ms, i))
        t0 += durs[i]
    fc.append('[%d:a]volume=0.55[mu]' % len(auds))
    fc.append(''.join('[a%d]' % i for i in range(len(auds))) +
              '[mu]amix=inputs=%d:duration=longest:normalize=0,alimiter=limit=0.95[aout]' % (len(auds)+1))
    ap = os.path.join(WORK, '%s_audio.m4a' % key)
    cmd += ['-filter_complex',';'.join(fc),'-map','[aout]','-c:a','aac','-b:a','192k',ap]
    sh(cmd)
    return ap


def main():
    print('DEPRECIADO: gerar_reels.py usa edge-tts (aposentado). Use gerar_reels_voz_natural.py (Gemini TTS Charon).')
    sys.exit(2)
    out = []
    for key, R in REELS.items():
        voice = R.get('voice', VOZ_PADRAO['voice'])
        if voice != VOZ_PADRAO['voice']:
            print('AVISO: %s usa %s, fora da voz padrao %s' % (key, voice, VOZ_PADRAO['voice']))
        pitch = R.get('pitch', VOZ_PADRAO['pitch'])
        rate = R.get('rate', VOZ_PADRAO['rate'])
        frames, auds, ds, durs = build(key, R, rate, pitch, voice)
        total = sum(durs)
        if total > 33.0:
            rate = '+45%'   # so acelera; o pitch grave (-18Hz) continua
            frames, auds, ds, durs = build(key, R, rate, pitch, voice)
            total = sum(durs)
        silent = segments(key, frames, durs)
        ap = audio(key, auds, durs, total)
        mp4 = os.path.join(vk.OUT, R['name'] + '.mp4')
        sh(['ffmpeg','-y','-i',silent,'-i',ap,'-c:v','copy','-c:a','copy','-shortest','-movflags','+faststart',mp4])
        capa = os.path.join(vk.OUT, R['name'] + '_capa-1080x1920.png')
        shutil.copy(frames[0], capa)
        print('== %s  voz=%s pitch=%s rate=%s  total=%.1fs' % (key, voice, pitch, rate, adur(mp4)))
        for i, (d, dur) in enumerate(zip(ds, durs)):
            print('   bloco %d  audio=%.2fs  cena=%.2fs  %s' % (i+1, d, dur, R['blocks'][i]['narr'][:48]))
        print('   mp4 %.1f MB   capa ok' % (os.path.getsize(mp4)/1048576))
        out.append(mp4)
    print('TOTAL', len(out))


if __name__ == '__main__':
    main()
