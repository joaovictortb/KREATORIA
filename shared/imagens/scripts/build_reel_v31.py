# -*- coding: utf-8 -*-
"""Reel v3.1 - correcoes da revisao do @perfil (nota 6/10):
- narracao reaproveitada (mp3 por bloco, sem gastar cota de TTS)
- gravura normalizada numa faixa unica de luminancia (~118) antes do overlay
- credito SAI da cena e vai para o cartao final (legivel)
- topbar/hairline ocultos no outro; sem legenda de narracao no outro
- kicker/referencia maiores (40px); headline nao repete a legenda
- legenda quebra no fim da frase (sem palavra orfa)
Uso: python build_reel_v31.py <slug>
"""
import os, sys, json, subprocess, re, math
from PIL import Image
import numpy as np

SCR = os.path.dirname(os.path.abspath(__file__))
VID = os.path.join(os.path.dirname(os.path.dirname(SCR)), "video")
IMG = os.path.dirname(SCR)
HANDLE = "@reencontroemfamilia"
GAP = 0.20          # padrao v3: pausa entre blocos <= 0,35 s
STOP_DUR = 0.30
STOP_SIL = 0.20
STOP_DB = -40
LEAD = 0.15
TAIL = 0.65
TARGET_LUM = 118    # faixa 110-125 pedida na revisao
TPL = os.path.join(SCR, "reel_v31_template.html")


def ffprobe_dur(p):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def prep_cena(src, dst, width=1400, target=TARGET_LUM):
    """Redimensiona para `width` e normaliza a luminancia media para ~target (gama)."""
    im = Image.open(src).convert("RGB")
    w, h = im.size
    nh = max(1, round(h * width / w))
    im = im.resize((width, nh), Image.LANCZOS)
    arr = np.asarray(im, dtype=np.float32)
    lum = 0.299*arr[:,:,0] + 0.587*arr[:,:,1] + 0.114*arr[:,:,2]
    cur = float(lum.mean())
    if cur > 1.0:
        g = math.log(max(cur, 1.0) / 255.0) / math.log(target / 255.0)
        g = max(0.05, g)
        arr = 255.0 * np.power(np.clip(arr / 255.0, 0.0, 1.0), 1.0 / g)
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(dst, quality=92)
    return cur


def speak_segments(src):
    """devolve [(ini, fim)] dos trechos com fala"""
    r = subprocess.run(["ffmpeg","-hide_banner","-i",src,"-af","silencedetect=noise=-35dB:d=0.95","-f","null","-"],
                       capture_output=True, text=True)
    e = r.stderr
    dur = ffprobe_dur(src)
    sil = []
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", e)]
    durs = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e)]
    for s, d in zip(starts, durs):
        sil.append((s, min(s + d, dur)))
    segs, cur = [], 0.0
    for s, d in sil:
        if s - cur > 0.12:
            segs.append((cur, s))
        cur = max(cur, d)
    if dur - cur > 0.12:
        segs.append((cur, dur))
    segs = [x for x in segs if x[1] - x[0] > 0.25]
    return segs


def extract(src, ini, fim, out):
    subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-ss",f"{ini:.3f}","-to",f"{fim:.3f}",
                    "-i",src,"-af","afade=t=in:st=0:d=0.02,afade=t=out:st=%.2f:d=0.04" % max(0,(fim-ini)-0.06),
                    "-ar","48000","-ac","2",out], check=True)


def build_audio(spec, proj):
    media = os.path.join(proj, "media")
    ok = os.path.join(proj, "_seg")
    os.makedirs(ok, exist_ok=True)
    blocks = spec["blocks"]
    wavs = []
    if spec.get("chunks"):
        for i, ch in enumerate(spec["chunks"]):
            w = os.path.join(ok, "b%d.wav" % i)
            subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-i",ch,
                "-af","silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB:detection=peak,"
                      "areverse,silenceremove=start_periods=1:start_silence=0.05:start_threshold=-45dB:detection=peak,"
                      "areverse,"
                      "silenceremove=stop_periods=-1:stop_duration=%s:stop_silence=%s:stop_threshold=%sdB,"
                      "afade=t=in:st=0:d=0.02" % (STOP_DUR, STOP_SIL, STOP_DB),
                "-ar","48000","-ac","2", w], check=True)
            wavs.append(w)
        print("blocos (arquivos):", [(os.path.basename(c), round(ffprobe_dur(w),2)) for c, w in zip(spec["chunks"], wavs)])
    else:
        src = spec["audio_source"]
        segs = speak_segments(src)
        print("trechos de fala:", [(round(a,2), round(b,2)) for a, b in segs])
        if len(segs) != len(blocks):
            print("AVISO: %d trechos para %d blocos" % (len(segs), len(blocks)))
        n = min(len(segs), len(blocks))
        for i in range(n):
            w = os.path.join(ok, "b%d.wav" % i)
            extract(src, segs[i][0], segs[i][1], w)
            wavs.append(w)
    sil = os.path.join(ok, "gap.wav")
    subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","lavfi",
                    "-i","anullsrc=r=48000:cl=stereo","-t",str(GAP),sil], check=True)
    lead = os.path.join(ok, "lead.wav")
    subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","lavfi",
                    "-i","anullsrc=r=48000:cl=stereo","-t",str(LEAD),lead], check=True)
    lst = os.path.join(ok, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        f.write("file '%s'\n" % lead.replace("\\","/"))
        for i, w in enumerate(wavs):
            f.write("file '%s'\n" % w.replace("\\","/"))
            if i < len(wavs) - 1:
                f.write("file '%s'\n" % sil.replace("\\","/"))
    out = os.path.join(media, "narracao.m4a")
    subprocess.run(["ffmpeg","-y","-hide_banner","-loglevel","error","-f","concat","-safe","0",
                    "-i",lst,"-af","loudnorm=I=-14:TP=-1.5:LRA=11","-c:a","aac","-b:a","192k",out], check=True)
    info, t = [], LEAD
    for i, w in enumerate(wavs):
        d = ffprobe_dur(w)
        info.append(dict(i=i, start=round(t,3), dur=round(d,3)))
        t += d + (GAP if i < len(wavs) - 1 else 0)
    total = round(t + TAIL, 3)
    print("duracao total:", total, "fala:", round(sum(x["dur"] for x in info),2),
          "(%.0f%%)" % (100*sum(x["dur"] for x in info)/total))
    return info, total


MAX_CUE = 3.5  # s - legibilidade 40+: nenhuma legenda parada mais que ~3,5 s

def cues_de(text, start, dur):
    """Quebra a legenda no fim da frase (pontuacao), sem palavra orfa, e
    limita cada cue a ~3,5 s (MAX_CUE) para nao ficar 'parada' na tela."""
    text = (text or "").strip()
    # 1) frases (terminam em ponto/interrogacao/exclamacao)
    frases = [s.strip() for s in re.findall(r'[^.!?]+[.!?]*', text) if s.strip()]
    if not frases:
        frases = [text]
    total_chars = sum(len(s) for s in frases)
    # largura maxima por cue para caber em ~MAX_CUE segundos (74 e o teto de linha)
    max_chars = int(MAX_CUE * total_chars / max(dur, 0.1)) if dur > 0 else 74
    max_chars = max(24, min(max_chars, 74))
    linhas = []
    for sent in frases:
        if len(sent) <= max_chars:
            linhas.append(sent)
        else:
            # frase longa: quebra nas virgulas/ponto-e-virgula/dois-pontos
            parts = [q.strip() for q in re.findall(r'[^,;:]+[,;:]*', sent) if q.strip()]
            if not parts:
                parts = [sent]
            cur = ""
            for q in parts:
                cand = (cur + " " + q).strip() if cur else q
                if cur and len(cand) > max_chars:
                    linhas.append(cur); cur = q
                else:
                    cur = cand
            if cur:
                linhas.append(cur)
    # evita orfao: ultima linha com 1 palavra junta na anterior
    while len(linhas) >= 2 and len(linhas[-1].split()) == 1 and (len(linhas[-2]) + 1 + len(linhas[-1])) <= max_chars:
        linhas[-2] = linhas[-2] + " " + linhas[-1]
        linhas.pop()
    nc = len(linhas)
    if nc == 0:
        return []
    pesos = [len(l) for l in linhas]
    tot = float(sum(pesos))
    out, t = [], start
    for l, p in zip(linhas, pesos):
        d = max(0.9, dur * p / tot)
        out.append((l, round(t,3), round(min(d, dur),3)))
        t += d
    return out


def build_html(spec, proj, info, total):
    au = os.path.join(proj, "media", "narracao.m4a")
    try:
        r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1", au], capture_output=True, text=True)
        spec["_audio_dur"] = float(r.stdout.strip())
    except Exception:
        spec["_audio_dur"] = total
    blocks = spec["blocks"]
    credits = [b["credit"] for b in blocks if b.get("kind") != "outro" and b.get("credit")]
    n = len(info)
    scenes, subs, kb, anim, cu = [], [], [], [], []
    tpl = open(TPL, encoding="utf-8").read()
    starts = [x["start"] for x in info]
    for i in range(n):
        st = starts[i]
        en = starts[i+1] if i+1 < n else total
        d = round(en - st, 3)
        b = blocks[i]
        if b.get("kind") == "outro":
            cred_lines = ""
            if credits:
                cred_lines = '<div class="oCreds">' + "".join(
                    f'<div class="oCredLine">{c}</div>' for c in credits) + '</div>'
            scenes.append(f'''
      <!-- FINAL PADRAO -->
      <div class="scene clip outro" data-start="{st:.3f}" data-duration="{d:.3f}" data-track-index="0">
        <div class="outroGlow"></div><div class="vignette"></div>
        <div class="outroBox">
          <img class="emblema" id="ol{i}" src="media/emblema.png" />
          <div class="oHand" id="oh{i}">{HANDLE}</div>
          <div class="oRule" id="or{i}"></div>
          <div class="oLine" id="ot{i}">A Palavra todos os dias</div>
          <div class="oRef" id="of{i}">{spec["ref"]}</div>
          {cred_lines}
        </div>
      </div>''')
            anim.append(f'        inAt("#ol{i}", {st:.3f}, 0.00, 24); inAt("#oh{i}", {st:.3f}, 0.22); inAt("#or{i}", {st:.3f}, 0.36, 0); inAt("#ot{i}", {st:.3f}, 0.44); inAt("#of{i}", {st:.3f}, 0.58);')
            anim.append(f'        tl.fromTo(".outro", {{opacity: 0}}, {{opacity: 1, duration: 0.30, ease: "none"}}, {st:.3f}); tl.set(".topbar", {{opacity: 0}}, {st:.3f}); tl.set(".hairline", {{opacity: 0}}, {st:.3f});')
        else:
            cls = "big q" if b.get("quote") else "big"
            partes = []
            for j, linha in enumerate(b.get("big", [])):
                partes.append(f'<div class="{cls}" id="bb{i}_{j}">{linha}</div>')
            small = f'<div class="small" id="sm{i}">{b["small"]}</div>' if b.get("small") else ""
            kick = f'<div class="kick" id="kk{i}">{b["kick"]}</div>' if b.get("kick") else ""
            rule = f'<div class="rule" id="rr{i}"></div>' if b.get("kick") else ""
            scenes.append(f'''
      <!-- CENA {i+1} -->
      <div class="scene clip" data-start="{st:.3f}" data-duration="{d:.3f}" data-track-index="0">
        <img id="i{i}" data-layout-allow-overflow src="media/cena{i}.jpg" />
        <div class="warm"></div><div class="vignette"></div>
        <div class="cap">
          {rule}{kick}
          {''.join(partes)}
          {small}
        </div>
      </div>''')
            zoom = 1.10 if i % 2 == 0 else 1.06
            x0 = -8 if i % 2 else 8
            kb.append([i, st, round(d,3), 1.03, zoom, x0, -x0])
            a = ''
            if b.get("kick"):
                a += f' inAt("#rr{i}", {st:.3f}, 0.05, 0); inAt("#kk{i}", {st:.3f}, 0.12);'
            for j in range(len(b.get("big", []))):
                a += f' inAt("#bb{i}_{j}", {st:.3f}, {0.20 + j*0.14:.2f});'
            if b.get("small"):
                a += f' inAt("#sm{i}", {st:.3f}, {0.20 + len(b.get("big",[]))*0.14 + 0.10:.2f});'
            anim.append(a.strip())
            if b.get("hide_topbar"):
                anim.append(f' tl.set(".topbar", {{opacity: 0}}, {st:.3f}); tl.set(".hairline", {{opacity: 0}}, {st:.3f}); tl.set(".topbar", {{opacity: 1}}, {en:.3f}); tl.set(".hairline", {{opacity: 1}}, {en:.3f});')
        if b.get("kind") != "outro":
            for idx, (txt, s, dd) in enumerate(cues_de(b["narr"], st, d)):
                cid = len(cu)
                subs.append(f'      <div class="sub" id="su{cid}"><span>{txt}</span></div>')
                cu.append(dict(i=cid, s=round(s,3), d=round(dd,3)))

    html = (tpl.replace("__DURATION__", f"{total:.3f}")
               .replace("__SCENES__", "\n".join(scenes))
               .replace("__SUBS__", "\n".join(subs))
               .replace("__REF__", spec["ref"])
               .replace("__HANDLE__", HANDLE)
               .replace("__KB__", json.dumps(kb, ensure_ascii=False))
               .replace("__ANIM__", "\n".join(anim))
               .replace("__CUES__", json.dumps(cu, ensure_ascii=False))
               .replace("__AUDIO_DUR__", "%.3f" % spec.get("_audio_dur", total)))
    open(os.path.join(proj, "index.html"), "w", encoding="utf-8").write(html)
    print("index.html escrito:", len(html), "bytes")


def main():
    slug = sys.argv[1]
    spec = json.load(open(os.path.join(SCR, "spec_%s.json" % slug), encoding="utf-8"))
    proj = os.path.join(VID, slug)
    media = os.path.join(proj, "media")
    os.makedirs(media, exist_ok=True)
    import shutil
    base = os.path.join(VID, "reel-efesios-v2", "media")
    for f in ["gsap.min.js", "Nunito-var.ttf", "PlayfairDisplay-var.ttf",
              "PlayfairDisplay-Italic-var.ttf", "CormorantGaramond-var.ttf"]:
        d_ = os.path.join(media, f)
        if not os.path.exists(d_):
            shutil.copy2(os.path.join(base, f), d_)
    # emblema com margem (nada tocando as bordas)
    emb_transp = os.path.join(IMG, "emblema-margem-transp.png")
    emb_margem = os.path.join(IMG, "emblema-margem.png")
    emb_src = emb_transp if os.path.exists(emb_transp) else (emb_margem if os.path.exists(emb_margem) else os.path.join(IMG, [x for x in os.listdir(IMG) if x.startswith("Emblema")][0]))
    shutil.copy2(emb_src, os.path.join(media, "emblema.png"))
    # imagens: copia + normaliza luminancia (sempre re-copia)
    for i, b in enumerate(spec["blocks"]):
        if b.get("kind") == "outro":
            continue
        src = b["img"]
        if not os.path.exists(src):
            raise SystemExit("imagem nao encontrada: " + src)
        dst = os.path.join(proj, "media", "cena%d.jpg" % i)
        cur = prep_cena(src, dst)
        print("cena%d <- %s  (lum %.0f -> ~%d)" % (i, os.path.basename(src), cur, TARGET_LUM))
    info, total = build_audio(spec, proj)
    build_html(spec, proj, info, total)


if __name__ == "__main__":
    main()
