"""Mistura a 'musica ambiente' (pad sintetizado, sem licenca) sob a narracao de um Reel.

Nao re-renderiza video: copia o stream de video (-c:v copy) e so refaz o audio.
Uso:
    python mix_pad_ambiente.py entrada.mp4 saida.mp4 [volume_pad]

Pad padrao: acordes lentos em La menor / menor natural (mesmos do pad_music do
gerar_reels.py v2, que o pipeline v3 perdeu), pico normalizado e depois
atenuado para ficar bem baixinho (-30 dBFS aprox.), so como colchao.
"""
import sys, os, subprocess, wave, tempfile
import numpy as np


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=noprint_wrappers=1:nokey=1", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def pad(total, path, sr=44100):
    n = int((total + 0.3) * sr)
    t = np.arange(n) / sr
    # Am - F - C - G (voz de orgao: fundamental forte + harmonicos fracos)
    chords = [[146.83, 220.0, 293.66, 369.99], [110.0, 164.81, 220.0, 277.18],
              [123.47, 185.0, 246.94, 293.66], [98.0, 146.83, 196.0, 246.94]]
    sig = np.zeros(n)
    seg = max(0.001, total / len(chords))
    for i, ch in enumerate(chords):
        s = i * seg
        e = min(total, (i + 1) * seg)
        win = np.clip((t - s) / 1.6, 0, 1) * np.clip((e + 0.7 - t) / 1.9, 0, 1)
        win = np.clip(win, 0, 1)
        for k, f in enumerate(ch):
            amp = 0.24 if k == 0 else 0.07
            sig += win * amp * (np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * f * 2 * t + 0.7))
    sig += 0.05 * np.sin(2 * np.pi * 73.42 * t) * np.clip(t / 2, 0, 1)
    k = np.hanning(9)
    k /= k.sum()
    sig = np.convolve(sig, k, mode="same")
    sig *= 0.9 + 0.1 * np.sin(2 * np.pi * 0.22 * t)
    sig *= np.clip(t / 1.2, 0, 1) * np.clip((total + 0.05 - t) / 1.7, 0, 1)
    sig *= 0.16 / max(1e-9, np.abs(sig).max())
    st = np.stack([sig, np.roll(sig, int(0.011 * sr))], 1)
    data = (np.clip(st, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())


def lufs(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                        "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    out = r.stderr
    i = out.rfind("I:")
    return out[i:i + 30].strip().splitlines()[0] if i > 0 else "?"


def main():
    src, dst = sys.argv[1], sys.argv[2]
    vol = float(sys.argv[3]) if len(sys.argv) > 3 else 0.34
    d = dur(src)
    tmp = tempfile.mkdtemp(prefix="pad_")
    p = os.path.join(tmp, "pad.wav")
    pad(d, p)
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", src, "-i", p,
                    "-filter_complex",
                    "[1:a]volume=%.3f,afade=t=in:st=0:d=1.5,afade=t=out:st=%.2f:d=1.8[pad];"
                    "[0:a][pad]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[aout]"
                    % (vol, max(0, d - 1.9)),
                    "-map", "0:v", "-map", "[aout]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", dst], check=True)
    print("ok:", dst)
    print("dur entrada %.2fs / saida %.2fs" % (d, dur(dst)))
    print("loudness entrada:", lufs(src))
    print("loudness saida  :", lufs(dst))


if __name__ == "__main__":
    main()
