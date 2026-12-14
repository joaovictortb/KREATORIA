# -*- coding: utf-8 -*-
"""Monta os Reels v3 do @reencontroemfamilia: narracao continua + infos na tela + final padrao.
Uso: python build_reel_v3.py <slug> [--audio|--html|--all]
"""
import os, sys, json, shutil, subprocess, urllib.request, urllib.parse

SHARED = r"C:\Users\João\agentes\os-xilas\shared"
IMG = os.path.join(SHARED, "imagens")
SCRIPTS = os.path.join(IMG, "scripts")
VID = os.path.join(SHARED, "video")
sys.path.insert(0, SCRIPTS)
import tts_gemini  # noqa

UA = {"User-Agent": "ReencontroEmFamilia/1.0 (uso editorial)"}
ATEMPO = "1.15"
GAP = 0.18


def baixar_wikimedia(termo_exato, destino):
    """Baixa a thumb de um arquivo do Commons pelo titulo exato e devolve o credito."""
    q = {"action": "query", "format": "json", "titles": termo_exato,
         "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": "1800"}
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)
    d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
    p = list(d["query"]["pages"].values())[0]
    ii = p["imageinfo"][0]
    md = ii.get("extmetadata", {})
    art = md.get("Artist", {}).get("value", "")
    import re
    art = re.sub("<[^>]+>", "", art).strip()
    lic = md.get("LicenseShortName", {}).get("value", "")
    if not os.path.exists(destino):
        data = urllib.request.urlopen(urllib.request.Request(ii["thumburl"], headers=UA), timeout=120).read()
        open(destino, "wb").write(data)
    return dict(file=os.path.basename(destino), title=p["title"], artist=art, license=lic)


def ffprobe_dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", p], capture_output=True, text=True)
    return float(r.stdout.strip())


def prep_audio(spec, proj):
    voz = os.path.join(proj, "_voz")
    os.makedirs(voz, exist_ok=True)
    partes, info = [], []
    for i, b in enumerate(spec["blocks"]):
        mp3 = os.path.join(voz, "b%02d.mp3" % i)
        wav = os.path.join(voz, "b%02d.wav" % i)
        if not os.path.exists(mp3):
            tts_gemini.synth(b["narr"], mp3)
        # atempo + normalizacao
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", mp3, "-af",
                        "atempo=%s,loudnorm=I=-15:TP=-1.5:LRA=9" % ATEMPO,
                        "-ar", "44100", "-ac", "2", wav], check=True)
        d = ffprobe_dur(wav)
        partes.append(wav)
        info.append({"i": i, "dur": d, "wav": wav})
    # silencio entre blocos
    sil = os.path.join(voz, "gap.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    "anullsrc=r=44100:cl=stereo", "-t", str(GAP), sil], check=True)
    lista = os.path.join(voz, "lista.txt")
    with open(lista, "w", encoding="utf-8") as f:
        for i, p in enumerate(partes):
            f.write("file '%s'\n" % p.replace("\\", "/"))
            f.write("file '%s'\n" % sil.replace("\\", "/"))
    out = os.path.join(proj, "media", "narracao.m4a")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista,
                    "-c:a", "aac", "-b:a", "192k", out], check=True)
    t = 0.0
    for x in info:
        x["start"] = t
        t += x["dur"] + GAP
    total = t
    return info, total


def cues(texto, ini, dur, maxc=92):
    """Divide a narracao em legendas curtas com tempos proporcionais ao tamanho."""
    import re
    frases = re.split(r"(?<=[.!?])\s+", texto.strip())
    grupos, cur = [], ""
    for fr in frases:
        if not cur:
            cur = fr
        elif len(cur) + 1 + len(fr) <= maxc:
            cur += " " + fr
        else:
            grupos.append(cur); cur = fr
    if cur:
        grupos.append(cur)
    tot = sum(len(g) for g in grupos)
    out, t = [], ini
    for g in grupos:
        d = dur * len(g) / tot
        out.append({"t": g, "s": t, "d": d})
        t += d
    return out


def build_html(spec, proj, info, total):
    import html as H
    scenes, kb, anim, subs = [], [], [], []
    for i, b in enumerate(spec["blocks"]):
        t0 = info[i]["start"]
        d = info[i]["dur"] + (0.9 if i == len(spec["blocks"]) - 1 else GAP)
        sx = 1.20 - 0.02 * i
        kb.append([i, t0, d, sx, 1.08 + 0.02 * i, 0, (-14 if i % 2 else 14)])
        bloco = ['    <div class="scene clip" data-start="%.2f" data-duration="%.2f" data-track-index="0">' % (t0, d),
                 '      <img id="i%d" data-layout-allow-overflow src="media/cena%d.jpg" />' % (i, i),
                 '      <div class="warm"></div><div class="vignette"></div>']
        if b.get("credit"):
            bloco.append('      <div class="credit" id="c%d">%s</div>' % (i, H.escape(b["credit"])))
        bloco.append('      <div class="cap">')
        if b.get("kick"):
            bloco.append('        <div class="kick" id="k%d">%s</div>' % (i, H.escape(b["kick"])))
            bloco.append('        <div class="rule" id="r%d"></div>' % i)
        cls = "big q" if b.get("quote") else "big"
        for j, ln in enumerate(b.get("big", [])):
            bloco.append('        <div class="%s" id="b%d%s">%s</div>' % (cls, i, "" if j == 0 else "x", H.escape(ln)))
        if b.get("small"):
            bloco.append('        <div class="small" id="s%d">%s</div>' % (i, H.escape(b["small"])))
        bloco.append('      </div>\n    </div>')
        scenes.append("\n".join(bloco))

    # final padrao
    last = spec["blocks"][-1]
    t0 = info[-1]["start"]
    d = info[-1]["dur"] + 0.9
    scenes.append("""    <div class="scene outro clip" data-start="%.2f" data-duration="%.2f" data-track-index="1">
      <div class="outroGlow"></div>
      <div class="outroBox">
        <img class="emblema" id="em" src="media/emblema.png" />
        <div class="oHand" id="oh">@reencontroemfamilia</div>
        <div class="oRule" id="or"></div>
        <div class="oLine" id="ol">A Palavra todos os dias</div>
        <div class="oRef" id="orf">%s</div>
      </div>
    </div>""" % (t0, d, H.escape(spec["ref"])))

    # legendas continuas
    for i, b in enumerate(spec["blocks"]):
        if i == len(spec["blocks"]) - 1:
            continue  # no final a legenda some (fica o cartao)
        for c in cues(b["narr"], info[i]["start"] + 0.15, info[i]["dur"] - 0.15):
            subs.append(c)
    subhtml = "\n".join('      <div class="sub" id="su%d"><span>%s</span></div>' % (n, H.escape(c["t"]))
                        for n, c in enumerate(subs))

    # entradas de texto
    for i, b in enumerate(spec["blocks"]):
        t0 = info[i]["start"]
        if b.get("kick"):
            anim.append('inAt("#k%d", %.2f, 0, 18);' % (i, t0 + 0.10))
            anim.append('inAt("#r%d", %.2f, 0, 0);' % (i, t0 + 0.32))
        for j in range(len(b.get("big", []))):
            anim.append('inAt("#b%d%s", %.2f, 0, 34);' % (i, "" if j == 0 else "x", t0 + 0.42 + 0.55 * j))
        if b.get("small"):
            anim.append('inAt("#s%d", %.2f, 0, 26);' % (i, t0 + 0.42 + 0.55 * len(b.get("big", []))))
        if b.get("credit"):
            anim.append('inAt("#c%d", %.2f, 0, 10);' % (i, t0 + 0.6))
    anim.append('inAt("#em", %.2f, 0, 24);' % (t0 + 0.05))
    anim.append('inAt("#oh", %.2f, 0, 30);' % (t0 + 0.35))
    anim.append('inAt("#or", %.2f, 0, 0);' % (t0 + 0.6))
    anim.append('inAt("#ol", %.2f, 0, 24);' % (t0 + 0.75))
    anim.append('inAt("#orf", %.2f, 0, 18);' % (t0 + 0.95))

    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "reel_v3_template.html"),
               encoding="utf-8").read()
    out = (tpl.replace("__DURATION__", "%.2f" % total)
              .replace("__REF__", H.escape(spec["ref"]))
              .replace("__HANDLE__", "@reencontroemfamilia")
              .replace("__SCENES__", "\n\n".join(scenes))
              .replace("__SUBS__", subhtml)
              .replace("__KB__", json.dumps(kb))
              .replace("__ANIM__", "\n      ".join(anim))
              .replace("__CUES__", json.dumps([{"i": n, "s": c["s"], "d": c["d"]} for n, c in enumerate(subs)])))
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(out)
    return total


def prep_media(spec, proj):
    m = os.path.join(proj, "media")
    os.makedirs(m, exist_ok=True)
    base = os.path.join(VID, "reel-efesios-v2", "media")
    for f in ["gsap.min.js", "Nunito-var.ttf", "PlayfairDisplay-var.ttf",
              "PlayfairDisplay-Italic-var.ttf", "CormorantGaramond-var.ttf"]:
        shutil.copy2(os.path.join(base, f), os.path.join(m, f))
    emb = [x for x in os.listdir(IMG) if x.lower().startswith("emblema")][0]
    shutil.copy2(os.path.join(IMG, emb), os.path.join(m, "emblema.png"))
    for i, b in enumerate(spec["blocks"]):
        if not b.get("img"):
            continue
        dst = os.path.join(m, "cena%d.jpg" % i)
        src = b["img"]
        if not os.path.exists(src) and b.get("img_title"):
            cr = baixar_wikimedia(b["img_title"], src)
            b["credit"] = "%s \u00b7 %s \u00b7 %s" % (cr["artist"], cr["title"].replace("File:", ""), cr["license"])
        if not os.path.exists(src):
            raise SystemExit("imagem nao encontrada: " + src)
        shutil.copy2(src, dst)
    for f in ["package.json", "hyperframes.json", "meta.json"]:
        s0 = os.path.join(VID, "reel-efesios-v2", f)
        d = os.path.join(proj, f)
        if not os.path.exists(d):
            shutil.copy2(s0, d)
    pj = os.path.join(proj, "package.json")
    j = json.load(open(pj, encoding="utf-8"))
    j["name"] = os.path.basename(proj)
    json.dump(j, open(pj, "w", encoding="utf-8"), indent=2)
    mj = os.path.join(proj, "meta.json")
    j = json.load(open(mj, encoding="utf-8"))
    j["id"] = os.path.basename(proj); j["name"] = os.path.basename(proj)
    json.dump(j, open(mj, "w", encoding="utf-8"), indent=2)


def main():
    slug = sys.argv[1]
    modo = sys.argv[2] if len(sys.argv) > 2 else "--all"
    spec = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "spec_" + slug + ".json"),
                          encoding="utf-8"))
    proj = os.path.join(VID, slug)
    os.makedirs(proj, exist_ok=True)
    prep_media(spec, proj)
    if modo in ("--audio", "--all"):
        info, total = prep_audio(spec, proj)
        json.dump({"info": info, "total": total}, open(os.path.join(proj, "_timing.json"), "w"), indent=1)
        for x in info:
            print("bloco %d: %.2fs  inicio %.2f" % (x["i"], x["dur"], x["start"]))
        print("TOTAL %.2fs" % total)
    if modo in ("--html", "--all"):
        t = json.load(open(os.path.join(proj, "_timing.json"), encoding="utf-8"))
        build_html(spec, proj, t["info"], t["total"])
        print("index.html escrito")


if __name__ == "__main__":
    main()
