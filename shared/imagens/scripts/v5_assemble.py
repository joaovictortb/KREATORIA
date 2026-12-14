# -*- coding: utf-8 -*-
"""Re-monta a narracao v5 (narracao.m4a + _timing5.json) a partir dos mp3 ja gerados, sem gastar TTS.
Permite ajustar ATEMPO/GAP sem regravar. Uso: python v5_assemble.py [slug ...]
"""
import os, sys, json, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
VID = r"C:\Users\João\agentes\os-xilas\shared\video"
ATEMPO = "1.18"
GAP = 0.22
GRAVE = ("rubberband=pitch=0.935:formant=shifted:transients=crisp,"
         "highpass=f=62,"
         "equalizer=f=95:t=q:w=1.0:g=3.0,"
         "equalizer=f=220:t=q:w=1.2:g=1.2,"
         "equalizer=f=3200:t=q:w=1.5:g=-1.5,"
         "deesser=i=0.4,"
         "acompressor=threshold=-22dB:ratio=3:attack=10:release=200,"
         "loudnorm=I=-15.5:TP=-1.5:LRA=9")


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", p], capture_output=True, text=True)
    return float(r.stdout.strip())


def main(slugs):
    out = {}
    for slug in slugs:
        proj = os.path.join(VID, slug)
        voz = os.path.join(proj, "_voz5")
        base = slug.replace("-v5", "-v4")
        spec = json.load(open(os.path.join(HERE, "spec_%s.json" % base), encoding="utf-8"))
        partes, info, t = [], [], 0.0
        for i, b in enumerate(spec["blocks"]):
            mp3 = os.path.join(voz, "b%02d.mp3" % i)
            wav = os.path.join(voz, "b%02d.wav" % i)
            if not os.path.exists(mp3):
                raise SystemExit("falta " + mp3)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-af",
                            "atempo=%s,%s" % (ATEMPO, GRAVE), "-ar", "44100", "-ac", "2", wav],
                           check=True)
            d = dur(wav)
            partes.append(wav)
            info.append({"i": i, "dur": round(d, 3), "start": round(t, 3)})
            t += d + GAP
        sil = os.path.join(voz, "gap.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=44100:cl=stereo", "-t", str(GAP), sil], check=True)
        lista = os.path.join(voz, "lista.txt")
        with open(lista, "w", encoding="utf-8") as f:
            for p in partes:
                f.write("file '%s'\n" % p.replace("\\", "/"))
                f.write("file '%s'\n" % sil.replace("\\", "/"))
        dst = os.path.join(proj, "media", "narracao.m4a")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista,
                        "-c:a", "aac", "-b:a", "192k", dst], check=True)
        json.dump({"info": info, "total": round(t, 3)},
                  open(os.path.join(proj, "_timing5.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        out[slug] = round(t, 3)
        print(slug, "total %.2fs" % t, [round(x["dur"], 2) for x in info], flush=True)
    print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:] or ["reel-rute-v5", "reel-efesios-v5"])
