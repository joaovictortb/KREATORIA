# -*- coding: utf-8 -*-
"""Monta os 3 videos (horizontal 1920x1080 e vertical 1080x1920) a partir de:
  - narracao (work/<video>/bN.wav + durations.json, feitos por narr.py)
  - imagens SDXL (work/<video>/imgN_h.png / imgN_v.png, feitos por imgs.py)
Cada cena: zoom lento na imagem, texto de tela, narracao, cartao final de 3 s.
Depois: capa (PNG) e trilha ambiente baixinha via mix_pad_ambiente.py.
Uso: py -I build.py [video ...]"""
import os, sys, json, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from textos import VIDEOS

WORK = os.path.join(HERE, "work")
OUT = os.path.join(HERE, "out")
EMBLEMA = r"C:\Users\João\agentes\os-xilas\shared\imagens\emblema-margem.png"
MIX = r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts\mix_pad_ambiente.py"
FONT_B = r"C:\Windows\Fonts\arialbd.ttf"
FONT_R = r"C:\Windows\Fonts\arial.ttf"
GAP = 0.22
CARD = 3.0
FPS = 30
FMT = {"h": (1920, 1080), "v": (1080, 1920)}
CTA = {"salmo91": "Manda pra alguém que precisa desse descanso.",
       "jose": "Manda pra quem precisa de um recomeço em família.",
       "jose1": "Segue a série pra não perder a parte dois.",
       "reflexao": "Manda pra quem precisa ouvir isso."}


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def cover(img, W, H):
    s = max(W / img.width, H / img.height)
    im = img.resize((int(img.width * s) + 1, int(img.height * s) + 1), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H)).convert("RGB")


def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def frame_with_text(src, W, H, text, out, ref):
    im = cover(Image.open(src), W, H)
    # faixa escura embaixo para o texto
    grad = Image.new("L", (1, H), 0)
    for y in range(H):
        a = int(210 * max(0.0, (y - H * 0.55) / (H * 0.45)))
        grad.putpixel((0, y), a)
    shade = Image.new("RGB", (W, H), (20, 12, 8))
    im = Image.composite(shade, im, grad.resize((W, H)))
    d = ImageDraw.Draw(im)
    fsz = int(W * 0.062) if W > H else int(W * 0.09)
    f = font(FONT_B, fsz)
    lines = wrap(d, text, f, W * 0.84)
    lh = int(fsz * 1.2)
    y0 = int(H * 0.78) - lh * len(lines) // 2
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        x = (W - tw) / 2
        d.text((x + 3, y0 + i * lh + 3), ln, font=f, fill=(0, 0, 0))
        d.text((x, y0 + i * lh), ln, font=f, fill=(250, 240, 226))
    # rodape com a marca
    fr = font(FONT_R, int(W * 0.024) if W > H else int(W * 0.035))
    d.text((W * 0.04, H - W * 0.06), "@reencontroemfamilia", font=fr, fill=(232, 195, 154))
    tw = d.textlength(ref, font=fr)
    d.text((W - W * 0.04 - tw, H - W * 0.06), ref, font=fr, fill=(232, 195, 154))
    im.save(out)
    return out


def card(W, H, cta, ref, out):
    im = Image.new("RGB", (W, H), (51, 36, 29))
    d = ImageDraw.Draw(im)
    if os.path.exists(EMBLEMA):
        e = Image.open(EMBLEMA).convert("RGBA")
        es = int(min(W, H) * 0.36)
        e = e.resize((es, es), Image.LANCZOS)
        im.paste(e, ((W - es) // 2, int(H * 0.22)), e)
    f1 = font(FONT_B, int(W * 0.052))
    f2 = font(FONT_R, int(W * 0.036))
    y = int(H * 0.60)
    for ln in wrap(d, cta, f1, W * 0.84):
        tw = d.textlength(ln, font=f1); d.text(((W - tw) / 2, y), ln, font=f1, fill=(250, 240, 226)); y += int(W * 0.068)
    y += int(W * 0.02)
    for ln in ["Comente amém", "@reencontroemfamilia · " + ref]:
        tw = d.textlength(ln, font=f2); d.text(((W - tw) / 2, y), ln, font=f2, fill=(232, 195, 154)); y += int(W * 0.05)
    im.save(out)
    return out


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("ffmpeg falhou: " + " ".join(cmd)[:300] + "\n" + r.stderr[-1200:])


def build(name, tag):
    v = VIDEOS[name]
    W, H = FMT[tag]
    wdir = os.path.join(WORK, name)
    tdir = os.path.join(HERE, "tmp", name + "_" + tag)
    os.makedirs(tdir, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    durs = json.load(open(os.path.join(wdir, "durations.json"), encoding="utf-8"))
    blocos = v["blocos"]
    ref = v["capa"]
    clips, starts, t = [], [], 0.0
    for i, (bid, _txt, tela) in enumerate(blocos):
        d = durs[bid]
        last = i == len(blocos) - 1
        seg = d + (GAP if not last else 0.8)
        starts.append(t)
        src = os.path.join(wdir, "img%d_%s.png" % (i, tag))
        fr = frame_with_text(src, W, H, tela, os.path.join(tdir, "f%d.png" % i), ref)
        clip = os.path.join(tdir, "c%d.mp4" % i)
        frames = int(round(seg * FPS))
        run(["ffmpeg", "-y", "-loop", "1", "-i", fr, "-t", "%.3f" % seg, "-vf",
             "scale=%d:%d,zoompan=z='min(zoom+0.0009,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=%dx%d:fps=%d,format=yuv420p" % (W * 2, H * 2, W, H, FPS),
             "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", clip])
        clips.append(clip)
        t += seg
    # cartao final (3 s)
    cd = card(W, H, CTA[name], ref, os.path.join(tdir, "card.png"))
    cclip = os.path.join(tdir, "card.mp4")
    run(["ffmpeg", "-y", "-loop", "1", "-i", cd, "-t", "%.2f" % CARD, "-r", str(FPS), "-c:v", "libx264",
         "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", cclip])
    clips.append(cclip)
    # concatena video
    lst = os.path.join(tdir, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for c in clips:
            f.write("file '%s'\n" % c.replace("\\", "/"))
    vid = os.path.join(tdir, "video.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid])
    # narracao: cada bloco no seu inicio, + silencio ate o fim do video
    total = t + CARD
    ins, fc = [], []
    for i, (bid, _txt, _tela) in enumerate(blocos):
        ins += ["-i", os.path.join(wdir, bid + ".wav")]
        ms = int(round(starts[i] * 1000))
        fc.append("[%d:a]adelay=%d|%d[a%d]" % (i, ms, ms, i))
    labels = "".join("[a%d]" % i for i in range(len(blocos)))
    fc.append("%samix=inputs=%d:duration=longest:normalize=0,apad=whole_dur=%.3f,atrim=0:%.3f[nar]" %
              (labels, len(blocos), total, total))
    narr = os.path.join(tdir, "narr.wav")
    run(["ffmpeg", "-y"] + ins + ["-filter_complex", ";".join(fc), "-map", "[nar]", "-ar", "44100", "-ac", "2", narr])
    raw = os.path.join(tdir, "raw.mp4")
    run(["ffmpeg", "-y", "-i", vid, "-i", narr, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-shortest", raw])
    final = os.path.join(OUT, "reencontro_%s_%s.mp4" % (name, "horizontal" if tag == "h" else "vertical"))
    # trilha ambiente baixinha (so o audio muda; video copiado)
    run(["py", "-I", MIX, raw, final])
    # capa
    capa_src = os.path.join(wdir, "img0_%s.png" % tag)
    capa = os.path.join(OUT, "reencontro_%s_%s_capa.png" % (name, "horizontal" if tag == "h" else "vertical"))
    frame_with_text(capa_src, W, H, v["capa"], capa, ref)
    print("OK", final, "%.1fs" % total, flush=True)
    return final, capa


if __name__ == "__main__":
    for n in (sys.argv[1:] or list(VIDEOS)):
        for tg in ("h", "v"):
            build(n, tg)
