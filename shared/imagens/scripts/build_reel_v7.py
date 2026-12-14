# -*- coding: utf-8 -*-
"""Correcao de fidelidade biblica no Reel de Rute 1:16 (v7):
adiciona "a noite" na citacao (narracao + texto de tela), sem mudar mais nada.

Pipeline cirurgico sobre o reel-rute-v6 (ja aprovado/publicado):
  1) regrava SO o bloco 2 (versiculo) via Gemini TTS (voz Charon, mesmo STYLE);
  2) aplica o MESMO tratamento de voz (atempo=1.18 + GRAVE) dos demais blocos;
  3) re-monta media/narracao.m4a a partir dos blocos _seg (b0,b1,b3,b4) + novo b2;
  4) reescreve _timing5.json;
  5) edita index.html (texto do versiculo + desloca o restante pelo delta).

Uso: python build_reel_v7.py [--delta X.XXX]   (--delta pula o TTS, para teste/ajuste)
"""
import os, sys, json, subprocess, shutil, re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

VID = r"C:\Users\João\agentes\os-xilas\shared\video"
SRC = os.path.join(VID, "reel-rute-v6")
DST = os.path.join(VID, "reel-rute-v7")
SEG = os.path.join(VID, "reel-rute-v4", "_seg")

ATEMPO = "1.18"
GRAVE = ("rubberband=pitch=0.935:formant=shifted:transients=crisp,"
         "highpass=f=62,"
         "equalizer=f=95:t=q:w=1.0:g=3.0,"
         "equalizer=f=220:t=q:w=1.2:g=1.2,"
         "equalizer=f=3200:t=q:w=1.5:g=-1.5,"
         "deesser=i=0.4,"
         "acompressor=threshold=-22dB:ratio=3:attack=10:release=200,"
         "loudnorm=I=-15.5:TP=-1.5:LRA=9")

STYLE = ("Leia em portugues do Brasil com voz masculina grave, de homem mais velho, narrador de Biblia: "
         "voz quente, rouca de idade, intima, como um avo contando uma historia serio e comovido. "
         "Ritmo calmo, pausas curtas e naturais nas virgulas e nos pontos, diccao clara, sem pressa, "
         "sem tom de propaganda e sem exagero dramatico. Nao leia estas instrucoes em voz alta. "
         "Leia apenas o texto a seguir:")

VERSE_NEW = ("Aonde quer que tu fores, irei eu, e onde quer que pousares à noite, "
             "ali pousarei eu; o teu povo é o meu povo, o teu Deus é o meu Deus.")


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", p], capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    delta = None
    if "--delta" in sys.argv:
        delta = float(sys.argv[sys.argv.index("--delta") + 1])

    if not os.path.exists(DST):
        shutil.copytree(SRC, DST, ignore=shutil.ignore_patterns("renders", ".hyperframes"))

    voz = os.path.join(DST, "_voz7")
    os.makedirs(voz, exist_ok=True)

    # ---- 1) regrava o bloco 2 (versiculo) ----
    raw = os.path.join(voz, "b2_novo.mp3")
    b2new = os.path.join(voz, "b2_novo.wav")
    if delta is None:
        import tts_gemini
        print("TTS bloco 2 (versiculo com 'a noite')...", flush=True)
        tts_gemini.synth(VERSE_NEW, raw, voice="Charon", style=STYLE)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                        "atempo=%s,%s" % (ATEMPO, GRAVE), "-ar", "44100", "-ac", "2", b2new],
                       check=True)
        old_b2 = dur(os.path.join(SEG, "b2.wav"))
        new_b2 = dur(b2new)
        delta = round(new_b2 - old_b2, 3)
        print("old_b2=%.3f new_b2=%.3f delta=%.3f" % (old_b2, new_b2, delta), flush=True)
    else:
        print("--delta %.3f (sem TTS)" % delta, flush=True)
        if not os.path.exists(b2new):
            raise SystemExit("faltou %s para modo --delta" % b2new)

    # ---- 2) re-monta narracao.m4a ----
    parts = [os.path.join(SEG, "lead.wav"), os.path.join(SEG, "b0.wav"), os.path.join(SEG, "gap.wav"),
             os.path.join(SEG, "b1.wav"), os.path.join(SEG, "gap.wav"), b2new,
             os.path.join(SEG, "gap.wav"), os.path.join(SEG, "b3.wav"), os.path.join(SEG, "gap.wav"),
             os.path.join(SEG, "b4.wav")]
    lista = os.path.join(voz, "lista.txt")
    with open(lista, "w", encoding="utf-8") as f:
        for p in parts:
            f.write("file '%s'\n" % p.replace("\\", "/"))
    out_m4a = os.path.join(DST, "media", "narracao.m4a")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista,
                    "-c:a", "aac", "-b:a", "192k", out_m4a], check=True)
    total = dur(out_m4a)
    print("narracao.m4a re-montada: %.3fs" % total, flush=True)

    # ---- 3) reescreve _timing5.json ----
    tj = os.path.join(DST, "_timing5.json")
    data = json.load(open(tj, encoding="utf-8"))
    for blk in data["info"]:
        if blk["i"] == 2:
            blk["dur"] = round(blk["dur"] + delta, 3)
        elif blk["i"] >= 3:
            blk["start"] = round(blk["start"] + delta, 3)
    data["total"] = round(data["total"] + delta, 3)
    json.dump(data, open(tj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("_timing5.json:", [(b["i"], b["start"], b["dur"]) for b in data["info"]], "total", data["total"], flush=True)

    # ---- 4) edita index.html ----
    idx = os.path.join(DST, "index.html")
    s = open(idx, encoding="utf-8").read()
    orig = s

    # 4a) texto do versiculo na tela (big) — 3 linhas -> 4 linhas com "a noite"
    s = s.replace(
        '<div class="big q" id="bb2_2">pousares, ali pousarei eu;</div>',
        '<div class="big q" id="bb2_2">pousares à noite,</div>\n      <div class="big q" id="bb2_3">ali pousarei eu;</div>')

    # 4b) legenda do versiculo (su7)
    s = s.replace('>e onde quer que pousares,<', '>e onde quer que pousares à noite,<')

    # 4c) animacao: entra bb2_3 (0.62) e atrasa sm2 (0.72 -> 0.86)
    s = s.replace('inAt("#bb2_2", 14.307, 0.48, undefined);',
                  'inAt("#bb2_2", 14.307, 0.48, undefined);\n      inAt("#bb2_3", 14.307, 0.62, undefined);')
    s = s.replace('inAt("#sm2", 14.307, 0.72, undefined);', 'inAt("#sm2", 14.307, 0.86, undefined);')

    # 4d) desloca o restante pelo delta (numeros exatos, sem casas extras)
    def shift(m, add):
        return "%.3f" % (float(m.group(0)) + add)

    # scene 2 duration + scene 3 start + outro start + total
    s = s.replace('data-duration="12.248"', 'data-duration="%.3f"' % (12.248 + delta))
    s = s.replace('data-start="26.555"', 'data-start="%.3f"' % (26.555 + delta))
    s = s.replace('data-start="33.249"', 'data-start="%.3f"' % (33.249 + delta))
    s = s.replace('data-duration="39.749"', 'data-duration="%.3f"' % (39.749 + delta))

    # GSAP: cena 3 (26.555) e outro (33.349)
    s = re.sub(r'(?<![.\d])26\.555(?![.\d])', lambda m: "%.3f" % (26.555 + delta), s)
    s = re.sub(r'(?<![.\d])33\.349(?![.\d])', lambda m: "%.3f" % (33.349 + delta), s)

    # CUES: su7 d=2.369 ; su8..su13 s
    s = s.replace('"i": 7, "s": 17.593, "d": 2.369', '"i": 7, "s": 17.593, "d": %.3f' % (2.369 + delta))
    for old_s in ["20.082", "21.675", "24.065", "26.555", "29.193", "30.511"]:
        # so dentro das cues (contexto "s":)
        s = re.sub(r'"s": %s' % re.escape(old_s), '"s": %.3f' % (float(old_s) + delta), s)

    if s == orig:
        raise SystemExit("NENHUMA substituicao aplicada — verifique os textos/gabaritos")

    open(idx, "w", encoding="utf-8").write(s)
    print("index.html editado. delta=%.3f total=%.3f" % (delta, 39.749 + delta), flush=True)
    print("DONE delta=%.3f" % delta)


if __name__ == "__main__":
    main()
