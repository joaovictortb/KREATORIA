# -*- coding: utf-8 -*-
"""Narracao v5 (mais realista e mais grave) dos Reels: Gemini TTS (Charon) + tratamento de voz de senhor.

- Le spec_<slug>.json (os textos 'narr' sao a fonte da verdade; o dicionario FIX corrige os textos
  que estavam diferentes da tela).
- Grava src/_voz5/<slug>/bXX.mp3 (cru) e bXX_grave.wav (tratado), monta media/narracao.m4a
  e grava _timing5.json com o inicio/duracao de cada bloco.
Uso: python v5_narracao.py <slug> [<slug> ...]
"""
import os, sys, json, subprocess, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tts_gemini

VID = r"C:\Users\João\agentes\os-xilas\shared\video"
ATEMPO = "1.13"          # narracao agil, sem atropelar
GAP = 0.22               # respiro entre blocos

STYLE = ("Leia em portugues do Brasil com voz masculina grave, de homem mais velho, narrador de Biblia: "
         "voz quente, rouca de idade, intima, como um avo contando uma historia serio e comovido. "
         "Ritmo calmo, pausas curtas e naturais nas virgulas e nos pontos, diccao clara, sem pressa, "
         "sem tom de propaganda e sem exagero dramatico. Nao leia estas instrucoes em voz alta. "
         "Leia apenas o texto a seguir:")

# textos corrigidos para bater com o que esta na tela
FIX = {
    ("reel-efesios-v5", 1): "Machucar é humano. Guardar a mágoa é escolha. E toda escolha pode se desfazer hoje.",
    ("reel-rute-v5", 1): "Noemi voltava pra sua terra, sem marido e sem os dois filhos. A nora, Rute, não aceitou se despedir.",
}

# voz de senhor: tom um pouco mais baixo, formante preservado, corpo grave e brilho controlado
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


def synth_retry(text, out):
    for a in range(8):
        try:
            return tts_gemini.synth(text, out, voice="Charon", style=STYLE)
        except Exception as e:
            msg = str(e)
            print("   retry", a + 1, type(e).__name__, msg[:120], flush=True)
            time.sleep(55 + 15 * a)
    raise SystemExit("TTS falhou: " + out)


def main(slugs):
    res = {}
    for slug in slugs:
        base = slug.replace("-v5", "-v4")
        spec = json.load(open(os.path.join(HERE, "spec_%s.json" % base), encoding="utf-8"))
        proj = os.path.join(VID, slug)
        voz = os.path.join(proj, "_voz5")
        os.makedirs(voz, exist_ok=True)
        os.makedirs(os.path.join(proj, "media"), exist_ok=True)
        partes, info, t = [], [], 0.0
        for i, b in enumerate(spec["blocks"]):
            texto = FIX.get((slug, i), b["narr"]).strip()
            mp3 = os.path.join(voz, "b%02d.mp3" % i)
            wav = os.path.join(voz, "b%02d.wav" % i)
            if not os.path.exists(mp3) or os.path.getsize(mp3) < 20000:
                print("  TTS bloco %d/%d" % (i + 1, len(spec["blocks"])), flush=True)
                synth_retry(texto, mp3)
                time.sleep(50)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-af",
                            "atempo=%s,%s" % (ATEMPO, GRAVE), "-ar", "44100", "-ac", "2", wav],
                           check=True)
            d = dur(wav)
            partes.append(wav)
            info.append({"i": i, "dur": round(d, 3), "start": round(t, 3), "texto": texto})
            t += d + GAP
            print("  bloco %d: %.2fs" % (i, d), flush=True)
        sil = os.path.join(voz, "gap.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=44100:cl=stereo", "-t", str(GAP), sil], check=True)
        lista = os.path.join(voz, "lista.txt")
        with open(lista, "w", encoding="utf-8") as f:
            for p in partes:
                f.write("file '%s'\n" % p.replace("\\", "/"))
                f.write("file '%s'\n" % sil.replace("\\", "/"))
        out = os.path.join(proj, "media", "narracao.m4a")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista,
                        "-c:a", "aac", "-b:a", "192k", out], check=True)
        total = t
        json.dump({"info": info, "total": round(total, 3)},
                  open(os.path.join(proj, "_timing5.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        res[slug] = {"total": round(total, 3), "narracao": out}
        print("TOTAL", slug, "%.2fs" % total, "->", out, flush=True)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:] or ["reel-rute-v5", "reel-efesios-v5"])
