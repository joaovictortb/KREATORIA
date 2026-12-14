# -*- coding: utf-8 -*-
"""Reels do @reencontroemfamilia - narracao realista (Gemini TTS, voz grave natural 'Charon').

Padrao vigente (regra Joao Victor, 2026-12-03): o edge-tts com pitch forcado foi aposentado
(soava robotico - "horrivel, quero qualidade"). Este renderer e o UNICO a usar para Reel novo.

Fluxo por bloco:
  1. synth Gemini (gemini-2.5-flash-preview-tts, voz Charon) -> _voz_gemini/<key>_bN_Charon.mp3
  2. atempo=1.15 (ritmo agil, sem soar apressado)             -> _voz_gemini/<key>_bN_Charon_t115.mp3
  3. cena + texto na tela (mesmos de reel_data.py / reel_kit) e mixagem com trilha suave.
Saida: nome base AAAA-MM-DD_pilar_tema_reel-1080x1920.mp4 + capa 1080x1920.
Requer GOOGLE_IMAGE_KEY no ambiente (mesma chave Gemini).
"""
import os, sys, subprocess, shutil
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import visual_kit as vk
import gerar_reels as G
import tts_gemini
from reel_data import REELS, VOZ_PADRAO

WORK = os.path.join(vk.OUT, '_reel_work')
os.makedirs(WORK, exist_ok=True)
VOZ_DIR = os.path.join(os.path.dirname(vk.OUT), '_voz_gemini')
os.makedirs(VOZ_DIR, exist_ok=True)

VOZ = VOZ_PADRAO.get('voice', 'Charon')
ATEMPO = str(VOZ_PADRAO.get('atempo', '1.15'))
CACHE = '_natural'  # sufixo de arquivos temporarios, para nao colidir com o cache do edge-tts


def gerar_voz(texto, key, i):
    """synth Gemini -> atempo=1.15, com cache por (key, bloco, voz)."""
    raw = os.path.join(VOZ_DIR, '%s_b%d_%s.mp3' % (key, i, VOZ))
    if not os.path.exists(raw):
        tts_gemini.synth(texto, raw, voice=VOZ)
    out = os.path.join(VOZ_DIR, '%s_b%d_%s_t%s.mp3' % (key, i, VOZ, ATEMPO.replace('.', '')))
    if not os.path.exists(out):
        G.sh(['ffmpeg', '-y', '-i', raw, '-filter:a', 'atempo=' + ATEMPO,
              '-c:a', 'libmp3lame', '-b:a', '192k', out])
    return out


def audio_mix(key, auds, durs, total):
    music = os.path.join(WORK, '%s_pad%s.wav' % (key, CACHE))
    G.pad_music(total, music)
    cmd = ['ffmpeg', '-y']
    for a in auds:
        cmd += ['-i', a]
    cmd += ['-i', music]
    fc, t0 = [], 0.0
    for i in range(len(auds)):
        fc.append('[%d:a]adelay=%d:all=1,volume=1.0[a%d]' % (i, int((t0 + 0.15) * 1000), i))
        t0 += durs[i]
    fc.append(''.join('[a%d]' % i for i in range(len(auds))) +
              'amix=inputs=%d:duration=longest:normalize=0,alimiter=limit=0.95[narm]' % len(auds))
    fc.append('[%d:a]volume=0.34[mu0]' % len(auds))
    fc.append('[mu0][narm]sidechaincompress=threshold=0.06:ratio=4:attack=15:release=380[mud]')
    fc.append('[narm][mud]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[aout]')
    ap = os.path.join(WORK, '%s_audio%s.m4a' % (key, CACHE))
    cmd += ['-filter_complex', ';'.join(fc), '-map', '[aout]', '-c:a', 'aac', '-b:a', '192k', ap]
    G.sh(cmd)
    return ap


def main():
    for key, R in REELS.items():
        frames, auds, ds, durs = [], [], [], []
        for i, b in enumerate(R['blocks']):
            fp = os.path.join(WORK, key + '_s%d.png' % i)
            if not os.path.exists(fp):
                G.render_frame(b, fp)
            frames.append(fp)
            narr = b.get('narr_fix') or b['narr']
            ap = gerar_voz(narr, key, i)
            auds.append(ap)
            d = G.adur(ap)
            ds.append(d)
            durs.append(max(3.2, d + 0.75))
        total = sum(durs)
        silent = G.segments(key + CACHE, frames, durs)
        ap = audio_mix(key, auds, durs, total)
        mp4 = os.path.join(vk.OUT, R['name'] + '.mp4')
        G.sh(['ffmpeg', '-y', '-i', silent, '-i', ap, '-c:v', 'copy', '-c:a', 'copy',
              '-shortest', '-movflags', '+faststart', mp4])
        capa = os.path.join(vk.OUT, R['name'] + '_capa-1080x1920.png')
        shutil.copy(frames[0], capa)
        print('== %s  voz=%s  total=%.1fs  %.1f MB  capa=ok' %
              (key, VOZ, G.adur(mp4), os.path.getsize(mp4) / 1048576))
        for i, (d, du) in enumerate(zip(ds, durs)):
            print('   bloco %d audio=%.2fs cena=%.2fs' % (i + 1, d, du))
    print('FIM')


if __name__ == '__main__':
    main()
