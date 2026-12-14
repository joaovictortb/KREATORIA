# -*- coding: utf-8 -*-
"""Reel Filipenses 4:6: voz (processa blocos) -> html -> render -> pad -> capa/contact sheet. Uso: python finish_filipenses.py [voz|html|render|pad|thumbs|all]"""
import os, re, sys, json, shutil, subprocess
from PIL import Image

R = r"C:\Users\João\agentes\os-xilas\shared"
P = R + r"\video\reel-filipenses-4-6"
V = P + r"\_voz"
CEN = R + r"\imagens\sdxl\cenas"
PAD = R + r"\imagens\scripts\ter_pad.wav"
FILHO = R + r"\video\reel-filho-prodigo"
ATEMPO_EXTRA = "1.14"
LEAD, GAP, TAIL = 0.15, 0.2, 0.4
env = dict(os.environ)
for k, v in list(env.items()):
    if len(v) > 1 and v[0] == '"' and v[-1] == '"':
        env[k] = v[1:-1]
step = sys.argv[1] if len(sys.argv) > 1 else "all"

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, **kw)
    print(" ".join(str(c) for c in cmd[:3]), "rc", r.returncode, (r.stderr or "")[-300:])
    return r

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())

NB = 5
if step in ("all", "voz"):
    os.makedirs(P + r"\media", exist_ok=True)
    for i in range(NB):
        run(["ffmpeg", "-y", "-v", "error", "-i", f"{V}\\b{i}.wav", "-af",
             f"atempo={ATEMPO_EXTRA},alimiter=limit=0.97", "-ar", "44100", "-ac", "2", f"{V}\\b{i}_f.wav"])
    for nm, d in (("lead", LEAD), ("gap", GAP), ("tail", TAIL)):
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-t", str(d), f"{V}\\{nm}.wav"])
    seq = ["lead"]
    for i in range(NB):
        seq.append(f"b{i}_f")
        if i < NB - 1:
            seq.append("gap")
    seq.append("tail")
    open(V + r"\lista.txt", "w").write("\n".join(f"file '{s}.wav'" for s in seq))
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", V + r"\lista.txt",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", P + r"\media\narracao.m4a"])
    d = {f"b{i}": round(dur(f"{V}\\b{i}_f.wav"), 3) for i in range(NB)}
    json.dump(d, open(V + r"\_durations_final.json", "w"), indent=1)
    print(d, "narracao", dur(P + r"\media\narracao.m4a"))

# ---------------- html ----------------
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")

if step in ("all", "html"):
    os.makedirs(P + r"\media", exist_ok=True)
    for f in os.listdir(FILHO + r"\media"):
        if f.endswith((".ttf", ".js", "emblema.png")):
            shutil.copy(FILHO + r"\media\\" + f, P + r"\media\\" + f)
    shutil.copy(FILHO + r"\package.json", P + r"\package.json")
    for i, n in enumerate(["fil_b0", "fil_b1", "fil_b2", "fil_b3a", "fil_b3b"]):
        Image.open(f"{CEN}\\{n}.png").convert("RGB").save(f"{P}\\media\\cena{i}.jpg", quality=93)
    d = json.load(open(V + r"\_durations_final.json"))
    st = []
    t = LEAD
    for i in range(NB):
        st.append(t)
        t += d[f"b{i}"] + GAP
    total = round(t - GAP + TAIL, 3)
    # cenas: (inicio, fim, kicker, [big], small, classe)
    b3 = d["b3"]
    b3_split = st[3] + b3 * 0.58
    scenes = [
        (0.0, st[1], "Oração da semana", ["Comece a semana", "sem carregar tudo", "sozinho."], None, False),
        (st[1], st[2], "A lista não acaba", ["Conta, trabalho,", "filho, conversa difícil."], None, False),
        (st[2], st[3], "Filipenses 4:6 · ARC",
         ["Não estejais inquietos", "por coisa alguma; antes,", "as vossas petições sejam", "em tudo conhecidas",
          "diante de Deus, pela oração", "e súplicas, com ação de graças."], None, True),
        (st[3], b3_split, "Ora comigo", ["Senhor, obrigado", "pela minha família."], "Eu te entrego esta semana.", False),
        (b3_split, st[4], "Peça paz", ["Paciência em casa", "e paz no coração."], "Amém.", False),
    ]
    scene_imgs = [0, 1, 2, 3, 4]
    outro_start = st[4]
    # subs: (bloco, [frases])
    subs_def = [
        (0, ["Oração pra começar a semana sem carregar tudo sozinho."]),
        (1, ["Conta, trabalho, filho, aquela conversa difícil.", "A lista não acaba."]),
        (2, ["Paulo escreveu: Não estejais inquietos por coisa alguma;",
             "antes, as vossas petições sejam em tudo conhecidas diante de Deus,",
             "pela oração e súplicas, com ação de graças."]),
        (3, ["Ora comigo. Senhor, obrigado pela minha família.", "Eu te entrego esta semana.",
             "Dá paciência dentro de casa e paz no coração. Amém."]),
    ]
    cues = []
    subs_html = []
    n = 0
    for b, frases in subs_def:
        tot = sum(len(x) for x in frases)
        s0 = st[b] if b else 0.0
        acc = 0
        for x in frases:
            s = st[b] + d[f"b{b}"] * acc / tot
            e = st[b] + d[f"b{b}"] * (acc + len(x)) / tot
            if b == 0:
                s = 0.0
            acc += len(x)
            cues.append({"i": n, "s": round(s, 3), "d": round(e - s + 0.05, 3)})
            subs_html.append(f'  <div class="sub" id="su{n}"><span>{esc(x)}</span></div>')
            n += 1
    src = open(FILHO + r"\index.html", encoding="utf-8").read()
    head = src.split('<div id="root"')[0]
    head = head.replace("<title></title>", "<title>Filipenses 4:6</title>").replace("</head>", "<style>.topbar .ref{white-space:nowrap;font-size:34px}</style></head>")
    html = [head, f'<div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">']
    tl = []
    for k, (a, b_, kick, bigs, small, verse) in enumerate(scenes):
        dd = round(b_ - a, 3)
        html.append(f'  <div class="scene clip" data-start="{a:.3f}" data-duration="{dd}" data-track-index="0">')
        html.append(f'    <img id="i{k}" data-layout-allow-overflow src="media/cena{k}.jpg" />')
        html.append('    <div class="warm"></div><div class="vignette"></div>')
        html.append('    <div class="cap">')
        html.append(f'      <div class="rule" id="rr{k}"></div><div class="kick" id="kk{k}">{esc(kick)}</div>')
        for j, line in enumerate(bigs):
            cl = "big q v" if verse else "big"
            html.append(f'      <div class="{cl}" id="bb{k}_{j}">{esc(line)}</div>')
        if small:
            html.append(f'      <div class="small" id="sm{k}">{esc(small)}</div>')
        html.append('    </div>\n  </div>')
        z0, z1 = (1.06, 1.1) if k % 2 == 0 else (1.03, 1.06)
        xa, xb = (8, -8) if k % 2 == 0 else (-8, 8)
        tl.append(f'tl.fromTo("#i{k}", {{scale:{z0}, x:{xa}}}, {{scale:{z1}, x:{xb}, duration:{dd}, ease:"none"}}, {a:.3f});')
        tl.append(f'inAt("#rr{k}",{a:.3f},0.05,0); inAt("#kk{k}",{a:.3f},0.12);')
        if verse:
            # 6 linhas: tempos proporcionais aos caracteres
            tot = sum(len(x) for x in bigs)
            acc = 0
            for j, line in enumerate(bigs):
                tl.append(f'inAt("#bb{k}_{j}",{a + 0.1 + (dd - 0.4) * acc / tot:.3f},0);')
                acc += len(line)
        else:
            for j in range(len(bigs)):
                tl.append(f'inAt("#bb{k}_{j}",{a:.3f},{0.20 + 0.14 * j:.2f});')
            if small:
                tl.append(f'inAt("#sm{k}",{a:.3f},{0.20 + 0.14 * len(bigs) + 0.1:.2f});')
    od = round(total - outro_start, 3)
    html.append(f'''  <div class="scene clip outro" data-start="{outro_start:.3f}" data-duration="{od}" data-track-index="0">
    <div class="outroGlow"></div><div class="vignette"></div>
    <div class="outroBox">
      <img class="emblema" id="olx" src="media/emblema.png" />
      <div class="oHand" id="ohx">@reencontroemfamilia</div>
      <div class="oRule" id="orx"></div>
      <div class="oLine" id="otx">A Palavra todos os dias</div>
      <div class="oCTA" id="ocx">Salve e envie para quem você ama</div>
      <div class="oMark" id="omx">Mande para alguém da sua família orar junto com você.</div>
      <div class="oRef" id="ofx">Filipenses 4:6 · ARC</div>
      <div class="oInfo" id="oix">Versículo do dia · histórias da Bíblia · orações</div>
    </div>
  </div>''')
    html.append('  <div class="topShade"></div><div class="frame"></div><div class="grain"></div>')
    html += subs_html
    html.append('  <div class="topbar" id="tb"><div class="ref">Filipenses 4:6 · ARC</div><div class="hand">@reencontroemfamilia</div></div>')
    html.append('  <div class="hairline"></div>')
    html.append(f'  <audio id="vo" class="clip" src="media/narracao.m4a" data-start="0" data-duration="{total}" data-track-index="9" preload="auto"></audio>')
    html.append('</div>')
    o = outro_start + 0.1
    js = ['<script src="media/gsap.min.js"></script>' if False else '',
          '<script>', 'const tl = gsap.timeline({ paused: true });']
    js.append('function inAt(sel, at, delay, y) { tl.fromTo(sel, { opacity: 0, y: y === undefined ? 30 : y, filter: "blur(12px)" }, { opacity: 1, y: 0, filter: "blur(0px)", duration: 0.50, ease: "power3.out" }, at + (delay || 0)); }')
    js += tl
    for nm, dl in (("olx", 0), ("ohx", 0.3), ("orx", 0.44), ("otx", 0.52), ("ocx", 0.62), ("omx", 0.72), ("ofx", 0.86), ("oix", 1.0)):
        js.append(f'inAt("#{nm}",{o:.3f},{dl});')
    js.append(f'tl.fromTo(".outro",{{opacity:0}},{{opacity:1,duration:0.28,ease:"none"}},{o:.3f});')
    a2, a3 = scenes[2][0], scenes[2][1]
    js.append(f'tl.set(".topbar",{{opacity:0}},{a2:.3f}); tl.set(".topbar",{{opacity:1}},{a3:.3f}); tl.set(".topbar",{{opacity:0}},{o:.3f});')
    js.append(f'tl.set(".hairline",{{opacity:0}},{a2:.3f}); tl.set(".hairline",{{opacity:1}},{a3:.3f}); tl.set(".hairline",{{opacity:0}},{o:.3f}); tl.set(".topShade",{{opacity:0}},{o:.3f});')
    js.append("const CUES=" + json.dumps(cues) + ";")
    js.append('CUES.forEach(function(c){tl.set("#su"+c.i,{opacity:1},c.s);tl.set("#su"+c.i,{opacity:0},c.s+c.d-0.06);});')
    js.append('window.__timelines["main"]=tl; tl.seek(0);</script></body></html>')
    # script gsap tag precisa vir antes
    body = "\n".join(html)
    out = body.replace('<div id="root"', '<script src="media/gsap.min.js"></script>\n<div id="root"', 1) + "\n" + "\n".join(x for x in js if x)
    open(P + r"\index.html", "w", encoding="utf-8").write(out)
    json.dump({"starts": st, "total": total, "split": b3_split}, open(P + r"\_timing.json", "w"))
    print("html ok total", total, "starts", [round(x, 2) for x in st])

if step in ("all", "render"):
    os.makedirs(P + r"\renders", exist_ok=True)
    r = run([r"C:\Program Files\nodejs\npx.CMD", "--yes", "hyperframes@0.10.10", "render", ".", "-o",
             "renders/reel-filipenses-4-6.mp4", "-q", "delivery"], cwd=P)
    print((r.stdout or "")[-600:])

if step in ("all", "pad"):
    src = P + r"\renders\reel-filipenses-4-6.mp4"
    out = P + r"\renders\reel-filipenses-4-6-pad.mp4"
    run(["ffmpeg", "-y", "-i", src, "-stream_loop", "-1", "-i", PAD, "-filter_complex",
         "[1:a]volume=-6dB[p];[0:a][p]amix=inputs=2:duration=first:normalize=0[a]",
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out])
    print(os.path.getsize(out) / 1e6, "MB", dur(out), "s")

if step in ("all", "thumbs"):
    out = P + r"\renders\reel-filipenses-4-6-pad.mp4"
    tm = json.load(open(P + r"\_timing.json"))
    st = tm["starts"]
    run(["ffmpeg", "-y", "-v", "error", "-ss", f"{st[2] + 2.0:.2f}", "-i", out, "-frames:v", "1", "-q:v", "2",
         P + r"\reel-filipenses-4-6_capa-1080x1920.jpg"])
    ts = [1.0, st[1] + 1.2, st[2] + 1.0, st[2] + 7.0, st[3] + 1.2, st[3] + 0.58 * 0 + 9.0, st[4] + 3.0, tm["total"] - 1.0]
    ims = []
    for k, t in enumerate(ts):
        f = P + f"\\_f{k}.png"
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{min(t, tm['total'] - 0.2):.2f}", "-i", out, "-frames:v", "1", f])
        ims.append(Image.open(f).convert("RGB").resize((270, 480)))
    sheet = Image.new("RGB", (270 * 4, 480 * 2))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % 4) * 270, (k // 4) * 480))
    sheet.save(P + r"\reel-filipenses-4-6_contact-sheet.jpg", quality=90)
    print("thumbs ok")
