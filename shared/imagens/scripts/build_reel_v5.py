# -*- coding: utf-8 -*-
"""Monta os Reels v5 (HyperFrames) a partir do spec + _timing5.json da narracao v5.

Correcoes sobre a v4 (pedido do @perfil e do Joao):
 - capa: o 1o quadro ja tem imagem e a headline nitida (nada de tela preta em 0s)
 - cartao final com CTA de salvar (46px) + informacao padrao
 - legenda igual ao texto da tela (usa o mesmo 'narr' que gerou o audio)
 - fundo escuro atras dos textos pequenos e faixa escura no topo (legibilidade)
 - moldura de quadro + grao do padrao em todas as cenas
Uso: python build_reel_v5.py <slug> [<slug> ...]
"""
import os, sys, json, shutil, re

HERE = os.path.dirname(os.path.abspath(__file__))
VID = r"C:\Users\João\agentes\os-xilas\shared\video"
HANDLE = "@reencontroemfamilia"
CTA = "Salve e envie para quem você ama"

FIX = {
    ("reel-efesios-v5", 1): "Machucar é humano. Guardar a mágoa é escolha. E toda escolha pode se desfazer hoje.",
    ("reel-rute-v5", 1): "Noemi voltava pra sua terra, sem marido e sem os dois filhos. A nora, Rute, não aceitou se despedir.",
}

CSS_EXTRA = """
      /* --- v5: moldura, faixa de topo, textos com fundo --- */
      .frame {
        position: absolute; inset: 40px; border: 2px solid rgba(232,195,154,0.26);
        border-radius: 10px; pointer-events: none; z-index: 40;
        box-shadow: inset 0 0 0 1px rgba(0,0,0,0.35);
      }
      .topShade {
        position: absolute; left: 0; top: 0; width: 1080px; height: 420px; z-index: 20;
        background: linear-gradient(180deg, rgba(10,7,4,0.70) 0%, rgba(10,7,4,0.35) 55%, rgba(10,7,4,0) 100%);
        pointer-events: none;
      }
      .topbar { z-index: 30; }
      .topbar .ref, .topbar .hand {
        background: rgba(12,8,5,0.55); padding: 8px 20px; border-radius: 10px;
        border: 1px solid rgba(232,195,154,0.14);
      }
      .cap { z-index: 30; }
      .kick { background: rgba(12,8,5,0.55); display: inline-block; padding: 10px 24px;
              border-radius: 10px; border: 1px solid rgba(232,195,154,0.14); }
      .small { background: rgba(12,8,5,0.55); display: inline-block; padding: 12px 24px;
               border-radius: 10px; border: 1px solid rgba(232,195,154,0.12); }
      .oCTA {
        font-family: "Nunito", sans-serif; font-weight: 800; font-size: 46px; line-height: 1.2;
        color: var(--cream); margin-top: 44px; letter-spacing: 0.01em;
        background: rgba(232,195,154,0.14); border: 2px solid rgba(232,195,154,0.55);
        padding: 18px 32px; border-radius: 18px;
      }
      .oMark { font-family: "Nunito", sans-serif; font-weight: 600; font-size: 31px;
               color: rgba(247,238,225,0.88); margin-top: 18px; letter-spacing: 0.01em;
               max-width: 820px; text-align: center; }
      .oInfo { font-family: "Nunito", sans-serif; font-weight: 500; font-size: 30px;
               color: rgba(247,238,225,0.78); margin-top: 22px; letter-spacing: 0.01em; }
"""


def chunks(texto, limite=34):
    """Quebra o texto da narracao em legendas curtas (mesmas palavras da tela)."""
    partes = re.split(r"(?<=[\.\!\?\:\;])\s+|(?<=,)\s+", texto.strip())
    partes = [p.strip() for p in partes if p.strip()]
    out = []
    for p in partes:
        if out and len(out[-1]) + 1 + len(p) <= limite:
            out[-1] = out[-1] + " " + p
        else:
            out.append(p)
    return out


def main(slugs):
    for slug in slugs:
        proj = os.path.join(VID, slug)
        v4 = os.path.join(VID, slug.replace("-v5", "-v4"))
        med = os.path.join(proj, "media")
        os.makedirs(med, exist_ok=True)
        for f in os.listdir(os.path.join(v4, "media")):
            if f == "narracao.m4a":
                continue
            src = os.path.join(v4, "media", f)
            dst = os.path.join(med, f)
            if not os.path.exists(dst):
                shutil.copy2(src, dst)
        it = json.load(open(os.path.join(proj, "_timing5.json"), encoding="utf-8"))
        info = it["info"]
        total = it["total"]
        base = slug.replace("-v5", "-v4")
        spec = json.load(open(os.path.join(HERE, "spec_%s.json" % base), encoding="utf-8"))
        blocks = spec["blocks"]
        ref = spec["ref"]
        n = len(blocks)
        # inicio de cada bloco (bloco 0 comeca em 0 = imagem no 1o quadro)
        starts = [0.0] + [info[i]["start"] for i in range(1, n)]
        cenas = n - 1  # o ultimo bloco e o cartao final
        H = []
        H.append('<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title></title>')
        H.append("<style>")
        H.append('      @font-face { font-family: "Playfair"; src: url("media/PlayfairDisplay-var.ttf"); font-weight: 400 900; }')
        H.append('      @font-face { font-family: "PlayfairIt"; src: url("media/PlayfairDisplay-Italic-var.ttf"); font-weight: 400 900; font-style: italic; }')
        H.append('      @font-face { font-family: "Cormorant"; src: url("media/CormorantGaramond-var.ttf"); font-weight: 300 700; }')
        H.append('      @font-face { font-family: "Nunito"; src: url("media/Nunito-var.ttf"); font-weight: 200 900; }')
        H.append("""
      :root { --ground: #0d0906; --cream: #F7EEE1; --gold: #E8C39A; --espresso: #38261E; }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1080px; height: 1920px; overflow: hidden; background: var(--ground); }
      #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; }
      .scene { position: absolute; inset: 0; overflow: hidden; }
      .scene img { position: absolute; inset: 0; width: 100%; height: 100%;
        object-fit: cover; object-position: center 42%;
        filter: sepia(0.40) saturate(0.90) contrast(1.06) brightness(0.97);
        transform-origin: 50% 45%; }
      .warm { position: absolute; inset: 0;
        background: linear-gradient(180deg, rgba(56,38,30,0.46) 0%, rgba(56,38,30,0.06) 26%, rgba(20,12,8,0.26) 60%, rgba(13,9,6,0.92) 100%); }
      .vignette { position: absolute; inset: 0;
        background: radial-gradient(ellipse 78% 62% at 50% 40%, rgba(0,0,0,0) 40%, rgba(10,7,5,0.50) 100%); }
      .grain { position: absolute; inset: -50px; opacity: 0.085; mix-blend-mode: overlay; pointer-events: none; z-index: 45;
        background-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='4' stitchTiles='stitch'/></filter><rect width='300' height='300' filter='url(%23n)'/></svg>");
        background-repeat: repeat; }
      .topbar { position: absolute; top: 252px; left: 120px; right: 120px; display: flex; justify-content: space-between; align-items: baseline; }
      .topbar .ref { font-family: "Nunito", sans-serif; font-weight: 800; font-size: 40px; letter-spacing: 0.10em; text-transform: uppercase; color: var(--gold); }
      .topbar .hand { font-family: "Nunito", sans-serif; font-weight: 600; font-size: 26px; letter-spacing: 0.02em; color: rgba(247,238,225,0.72); }
      .hairline { position: absolute; top: 316px; left: 120px; right: 120px; height: 1px; z-index: 30;
        background: linear-gradient(90deg, rgba(232,195,154,0) 0%, rgba(232,195,154,0.55) 50%, rgba(232,195,154,0) 100%); }
      .cap { position: absolute; left: 120px; right: 120px; bottom: 820px; text-align: center; color: var(--cream); }
      .kick { font-family: "Nunito", sans-serif; font-weight: 700; font-size: 40px; letter-spacing: 0.12em; text-transform: uppercase; color: var(--gold); margin-bottom: 30px; }
      .big { font-family: "Playfair", serif; font-weight: 700; font-size: 86px; line-height: 1.06; letter-spacing: -0.01em; text-shadow: 0 6px 40px rgba(0,0,0,0.78); }
      .big.q { font-family: "PlayfairIt", serif; font-style: italic; font-weight: 500; font-size: 68px; line-height: 1.16; }
      .small { font-family: "Nunito", sans-serif; font-weight: 500; font-size: 34px; line-height: 1.35; color: var(--gold); margin-top: 28px; letter-spacing: 0.02em; }
      .rule { width: 120px; height: 3px; background: var(--gold); margin: 0 auto 30px auto; opacity: 0.85; }
      .sub { position: absolute; left: 120px; right: 120px; bottom: 600px; text-align: center; opacity: 0; z-index: 35; }
      .sub span { display: inline-block; font-family: "Nunito", sans-serif; font-weight: 700; font-size: 40px; line-height: 1.28; color: var(--cream);
        background: rgba(13,9,6,0.62); border: 1px solid rgba(232,195,154,0.16); padding: 14px 26px; border-radius: 16px; }
      .outro { background: radial-gradient(ellipse 70% 55% at 50% 42%, #241812 0%, #0d0906 72%); }
      .outroGlow { position: absolute; inset: 0; background: radial-gradient(ellipse 46% 30% at 50% 44%, rgba(232,195,154,0.16) 0%, rgba(232,195,154,0) 70%); }
      .outroBox { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
      .scene .outroBox .emblema { position: static; inset: auto; width: 560px; height: 560px; object-fit: contain; object-position: center;
        border-radius: 0; box-shadow: none; filter: drop-shadow(0 18px 34px rgba(0,0,0,0.55)); transform: none; transform-origin: center; margin: 0 0 44px 0; }
      .oHand { font-family: "Playfair", serif; font-weight: 700; font-size: 72px; color: var(--cream); letter-spacing: -0.005em; }
      .oRule { width: 140px; height: 3px; background: var(--gold); opacity: 0.85; margin: 30px 0; }
      .oLine { font-family: "Nunito", sans-serif; font-weight: 500; font-size: 40px; color: var(--gold); letter-spacing: 0.04em; }
      .oRef { font-family: "Nunito", sans-serif; font-weight: 700; font-size: 38px; letter-spacing: 0.18em; text-transform: uppercase; color: rgba(247,238,225,0.86); margin-top: 28px; }
""")
        H.append(CSS_EXTRA)
        H.append("</style></head><body>")
        H.append('<script src="media/gsap.min.js"></script>')
        H.append('<div id="root" data-composition-id="main" data-start="0" data-duration="%.3f" data-width="1080" data-height="1920">' % total)

        anims = []
        kb = []
        for i in range(cenas):
            b = blocks[i]
            s = starts[i]
            e = starts[i + 1] if i + 1 < n else total
            d = round(e - s, 3)
            H.append('  <div class="scene clip" data-start="%.3f" data-duration="%.3f" data-track-index="0">' % (s, d))
            H.append('    <img id="i%d" data-layout-allow-overflow src="media/cena%d.jpg" />' % (i, i))
            H.append('    <div class="warm"></div><div class="vignette"></div>')
            H.append('    <div class="cap">')
            H.append('      <div class="rule" id="rr%d"></div><div class="kick" id="kk%d">%s</div>' % (i, i, b.get("kick", "")))
            bigs = b.get("big") or []
            cls = "big q" if b.get("quote") else "big"
            for j, t in enumerate(bigs):
                H.append('      <div class="%s" id="bb%d_%d">%s</div>' % (cls, i, j, t))
            if b.get("small"):
                H.append('      <div class="small" id="sm%d">%s</div>' % (i, b["small"]))
            H.append('    </div>')
            H.append('  </div>')
            kb.append([i, s, d, 1.06 if i == 0 else 1.03, 1.10 if i % 2 == 0 else 1.06,
                       8 if i % 2 == 0 else -8, -8 if i % 2 == 0 else 8])
            if i > 0:
                anims.append(("rr%d" % i, s, 0.05, 0))
                anims.append(("kk%d" % i, s, 0.12, None))
                for j in range(len(bigs)):
                    anims.append(("bb%d_%d" % (i, j), s, 0.20 + 0.14 * j, None))
                if b.get("small"):
                    anims.append(("sm%d" % i, s, 0.20 + 0.14 * len(bigs) + 0.10, None))

        # cartao final: emblema, @, linha, referencia, CTA e info padrao
        os_ = starts[n - 1]
        H.append('  <div class="scene clip outro" data-start="%.3f" data-duration="%.3f" data-track-index="0">' % (os_, round(total - os_, 3)))
        H.append('    <div class="outroGlow"></div><div class="vignette"></div>')
        H.append('    <div class="outroBox">')
        H.append('      <img class="emblema" id="ol%d" src="media/emblema.png" />' % cenas)
        H.append('      <div class="oHand" id="oh%d">%s</div>' % (cenas, HANDLE))
        H.append('      <div class="oRule" id="or%d"></div>' % cenas)
        H.append('      <div class="oLine" id="ot%d">A Palavra todos os dias</div>' % cenas)
        H.append('      <div class="oCTA" id="oc%d">%s</div>' % (cenas, CTA))
        H.append('      <div class="oMark" id="om%d">%s</div>' % (cenas, blocks[-1]["narr"].strip()))
        H.append('      <div class="oRef" id="of%d">%s</div>' % (cenas, ref))
        H.append('      <div class="oInfo" id="oi%d">Versículo do dia · histórias da Bíblia · orações</div>' % cenas)
        H.append('    </div>')
        H.append('  </div>')

        H.append('  <div class="topShade"></div>')
        H.append('  <div class="frame"></div>')

        # legendas a partir do texto que gerou o audio (igual ao da tela)
        cues = []
        cid = 0
        for i in range(n - 1):
            b = blocks[i]
            texto = FIX.get((slug, i), b["narr"]).strip()
            ch = chunks(texto)
            s0 = starts[i]
            span = (starts[i + 1] if i + 1 < n else total) - s0 - 0.10
            tot = sum(len(c) for c in ch) or 1
            t = s0
            for c in ch:
                dd = span * len(c) / tot
                cues.append((cid, c, round(t, 3), round(max(dd - 0.12, 0.6), 3)))
                cid += 1
                t += dd

        H.append('  <div class="grain"></div>')
        for (k, c, s, d) in cues:
            H.append('  <div class="sub" id="su%d"><span>%s</span></div>' % (k, c))
        H.append('  <div class="topbar"><div class="ref">%s</div><div class="hand">%s</div></div>' % (ref, HANDLE))
        H.append('  <div class="hairline"></div>')
        H.append('  <audio id="vo" class="clip" src="media/narracao.m4a" data-start="0" data-duration="%.3f" data-track-index="9" preload="auto"></audio>' % total)
        H.append('</div>')
        H.append("""
    <script>
      const tl = gsap.timeline({ paused: true });
      const KB = %s;
      KB.forEach(function (k) {
        tl.fromTo("#i" + k[0], { scale: k[3], x: k[5] }, { scale: k[4], x: k[6], duration: k[2], ease: "none" }, k[1]);
      });
      function inAt(sel, at, delay, y) {
        tl.fromTo(sel, { opacity: 0, y: y === undefined ? 30 : y, filter: "blur(12px)" },
          { opacity: 1, y: 0, filter: "blur(0px)", duration: 0.50, ease: "power3.out" }, at + (delay || 0));
      }
""" % json.dumps(kb))
        for (sel, s, dly, y) in anims:
            H.append('      inAt("#%s", %.3f, %.2f, %s);' % (sel, s, dly, "0" if y == 0 else "undefined"))
        # cartao final
        for (sel, dly, y) in [("ol%d" % cenas, 0.00, 24), ("oh%d" % cenas, 0.30, None), ("or%d" % cenas, 0.44, 0),
                              ("ot%d" % cenas, 0.52, None), ("oc%d" % cenas, 0.62, None), ("om%d" % cenas, 0.72, None), ("of%d" % cenas, 0.86, None),
                              ("oi%d" % cenas, 1.00, None)]:
            H.append('      inAt("#%s", %.3f, %.2f, %s);' % (sel, os_ + 0.10, dly, "0" if y == 0 else "undefined"))
        H.append('      tl.fromTo(".outro", {opacity: 0}, {opacity: 1, duration: 0.28, ease: "none"}, %.3f);' % (os_ + 0.10))
        H.append('      tl.set(".topbar", {opacity: 0}, %.3f); tl.set(".hairline", {opacity: 0}, %.3f);' % (os_ + 0.10, os_ + 0.10))
        H.append('      tl.set(".topShade", {opacity: 0}, %.3f);' % (os_ + 0.10))
        H.append("      const CUES = %s;" % json.dumps([{"i": k, "s": s, "d": d} for (k, c, s, d) in cues]))
        H.append("""
      CUES.forEach(function (c) {
        tl.set("#su" + c.i, { opacity: 1 }, c.s);
        tl.set("#su" + c.i, { opacity: 0 }, c.s + c.d - 0.06);
      });
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script></body></html>
""")
        out = os.path.join(proj, "index.html")
        open(out, "w", encoding="utf-8").write("\n".join(H))
        print("ok", slug, "%.2fs" % total, "cenas", cenas, "cues", len(cues), "->", out)


if __name__ == "__main__":
    main(sys.argv[1:] or ["reel-rute-v5", "reel-efesios-v5"])
