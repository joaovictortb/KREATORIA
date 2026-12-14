"""Montagem no formato do José do Egito (aprovado pelo João em 10/12 como o padrão).

    python -m estudio.render_jose <serie> <parte> [--formatos vertical]

Portado de shared/video/jose-v3/render.py:
- imagem parada com paralaxe de profundidade (Depth Anything V2 Small, CPU) ou clipe LTX esticado;
- fusão entre planos, vinheta, poeira de luz dourada;
- legenda de até 3 palavras numa linha, revelada palavra por palavra (a dita em dourado);
- referência no canto superior esquerdo + @reencontroemfamilia; título no começo de cada bloco;
- placa final; narração (um áudio por bloco) + música baixa que sobe no fim.
Entradas: pN/tempos_blocos.json (narracao.py, formato "jose"), pN/img/cenaNN_v.png, pN/clips/cenaNN_v.mp4.
"""
import argparse, json, math, os, re, subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import sons
from .serie import Serie

FPS = 30
GAP_PADRAO = 0.35   # respiro entre blocos de narração (serie.json ritmo.gap sobrescreve)
INICIO = 0.4        # silêncio antes da primeira fala
CAUDA = 4.0         # placa final
XF = 0.45           # fusão entre planos
GANCHO_SEG = 3.6    # tempo da frase do gancho na tela (desde o quadro 0)
GOLD = (240, 196, 106, 255); WHITE = (255, 250, 240, 255)
VOZ_LUFS, MUSICA_LUFS = -15, -30   # mixagem do José: música bem baixa, sobe no final
AMBIENTE_DB = 0     # ajuste fino do ambiente (a biblioteca já vem no volume de cada tipo, ver sons.ALVO)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout)


def F(nome, tam):
    return ImageFont.truetype("C:/Windows/Fonts/" + nome, tam)


FONTE_GANCHO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes", "Cinzel-var.ttf")   # OFL 1.1, escolhida pelo João 10/12


def F_gancho(tam):
    """Cinzel peso 800: estilo inscrição romana / cartaz de filme bíblico."""
    f = ImageFont.truetype(FONTE_GANCHO, tam)
    f.set_variation_by_axes([800])
    return f


def profundidade(P, nomes):
    """Mapas de profundidade (0..1) em pN/depth/<nome>.npy; calcula só os que faltam."""
    pasta = os.path.join(P, "depth"); os.makedirs(pasta, exist_ok=True)
    faltam = [n for n in nomes if not os.path.exists(os.path.join(pasta, n + ".npy"))]
    if not faltam:
        return
    from transformers import pipeline
    est = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Small-hf", device="cpu")
    for n in faltam:
        d = np.array(est(Image.open(os.path.join(P, "img", n + ".png")))["depth"]).astype(np.float32)
        np.save(os.path.join(pasta, n + ".npy"), (d - d.min()) / (d.max() - d.min() + 1e-6))
        print("profundidade", n, flush=True)


def linha_do_tempo(s, n, P):
    """Blocos (áudio), planos (uma cena por trecho da fala) e grupos de legenda de até 3 palavras."""
    tb = json.load(open(os.path.join(P, "tempos_blocos.json"), encoding="utf-8"))
    blocos, planos, grupos = [], [], []
    t0 = INICIO
    GAP = s.ritmo.get("gap", GAP_PADRAO)
    for b in sorted(tb, key=lambda x: x["b"]):
        d = dur(b["wav"]); ws = b["palavras"]
        blocos.append(dict(b=b["b"], s=t0, d=d, wav=b["wav"], ref=b["ref"], titulo=b.get("titulo", ""), quem=b.get("quem", "")))
        atual = []
        for k, w in enumerate(ws):
            atual.append((w["w"], t0 + w["t"], t0 + w["t"] + w["d"]))
            if len(atual) >= 3 or re.search(r"[.!?]$", w["w"]) or (re.search(r"[,;:]$", w["w"]) and len(atual) >= 2) or k == len(ws) - 1:
                grupos.append(atual); atual = []
        # cada cena entra na primeira palavra da sua frase
        k = 0; inicios = []
        for frase in b["frases"]:
            inicios.append(t0 if not inicios else t0 + ws[min(k, len(ws) - 1)]["t"] - 0.15)
            k += len(frase.split())
        inicios.append(t0 + d + GAP)
        for i, c in enumerate(b["cenas"]):
            planos.append(dict(img=f"cena{c:02d}_v", s=inicios[i], e=inicios[i + 1]))
        t0 += d + GAP
    planos[0]["s"] = 0.0
    fim = t0 + CAUDA
    planos[-1]["e"] = fim
    return blocos, planos, grupos, fim


class Parada:
    """Imagem parada com paralaxe: perto se move mais que longe (mapa de profundidade)."""
    def __init__(self, P, nome, idx, W, H):
        im = np.array(Image.open(os.path.join(P, "img", nome + ".png")).convert("RGB"))
        k = max(W / im.shape[1], H / im.shape[0])
        im = cv2.resize(im, (math.ceil(im.shape[1] * k), math.ceil(im.shape[0] * k)), interpolation=cv2.INTER_LANCZOS4)
        y = (im.shape[0] - H) // 2; x = (im.shape[1] - W) // 2
        self.im = im[y:y + H, x:x + W]
        dp = np.load(os.path.join(P, "depth", nome + ".npy"))
        k = max(W / dp.shape[1], H / dp.shape[0])
        dp = cv2.resize(dp, (math.ceil(dp.shape[1] * k), math.ceil(dp.shape[0] * k)))
        y = (dp.shape[0] - H) // 2; x = (dp.shape[1] - W) // 2
        self.d = cv2.GaussianBlur(dp[y:y + H, x:x + W], (0, 0), 14) - 0.5
        self.gx, self.gy = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2, np.arange(H, dtype=np.float32) - H / 2)
        self.idx, self.W, self.H = idx, W, H

    def quadro(self, p):
        W, H = self.W, self.H
        q = p if self.idx % 2 == 0 else 1 - p          # alterna aproximar / afastar
        z = 1.06 + 0.07 * q + self.d * (0.02 + 0.07 * q)
        lado = 1 if self.idx % 4 < 2 else -1
        mx = self.gx / z + W / 2 + lado * (p - 0.5) * (14 + 56 * self.d)
        my = self.gy / z + H / 2 + (p - 0.5) * 18 * self.d
        return cv2.remap(self.im, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


class Panoramica:
    """Câmera passando na horizontal pela imagem (pedido do João 12/12): mostra no vertical o que fica nas laterais.
    A imagem é ampliada até sobrar pelo menos SOBRA_PAN da largura do quadro para percorrer; o sentido alterna
    entre cenas seguidas e o movimento começa e termina suave."""
    SOBRA_PAN = 0.30

    def __init__(self, P, nome, idx, W, H):
        im = np.array(Image.open(os.path.join(P, "img", nome + ".png")).convert("RGB"))
        k = max(H / im.shape[0], W * (1 + self.SOBRA_PAN) / im.shape[1])
        im = cv2.resize(im, (math.ceil(im.shape[1] * k), math.ceil(im.shape[0] * k)), interpolation=cv2.INTER_LANCZOS4)
        y = (im.shape[0] - H) // 2
        self.im = np.ascontiguousarray(im[y:y + H])
        self.curso = self.im.shape[1] - W
        self.ida = idx % 2 == 0
        self.W, self.H = W, H

    def quadro(self, p):
        e = p * p * (3 - 2 * p)                      # começa e termina devagar
        x = self.curso * (e if self.ida else 1 - e)
        m = np.float32([[1, 0, -x], [0, 1, 0]])      # deslocamento com fração de pixel: sem tremido
        return cv2.warpAffine(self.im, m, (self.W, self.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


class Clipe:
    """Clipe LTX esticado para durar o plano inteiro, com interpolação entre quadros."""
    def __init__(self, caminho, duracao, W, H):
        cap = cv2.VideoCapture(caminho); self.fr = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
            k = max(W / f.shape[1], H / f.shape[0])
            f = cv2.resize(f, (math.ceil(f.shape[1] * k), math.ceil(f.shape[0] * k)), interpolation=cv2.INTER_LANCZOS4)
            y = (f.shape[0] - H) // 2; x = (f.shape[1] - W) // 2
            f = f[y:y + H, x:x + W]
            self.fr.append(cv2.addWeighted(f, 1.35, cv2.GaussianBlur(f, (0, 0), 2), -0.35, 0))
        cap.release()
        if len(self.fr) < 2:
            raise RuntimeError(f"clipe sem quadros: {caminho}")
        self.duracao = duracao

    def quadro(self, p):
        n = len(self.fr)
        vel = min(1.0, (n / 24) / self.duracao)
        x = min(n - 1.001, max(0, p * self.duracao * vel * 24))
        i = int(x); a = x - i
        return cv2.addWeighted(self.fr[i], 1 - a, self.fr[i + 1], a, 0)


def camada(desenho, W, H):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    desenho(ImageDraw.Draw(im))
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sombra.paste((0, 0, 0, 210), (0, 0), im.split()[3])
    sombra = sombra.filter(ImageFilter.GaussianBlur(7))
    sombra.alpha_composite(im)
    caixa = sombra.getbbox()
    if not caixa:
        return None
    a = np.array(sombra.crop(caixa), np.float32)
    return caixa, a[..., :3], a[..., 3:] / 255


def por(f, cam, alfa=1.0, dy=0):
    if cam is None or alfa <= 0:
        return
    (x0, y0, x1, y1), rgb, a = cam
    y0 += dy; y1 += dy
    if y1 > f.shape[0]:
        return
    reg = f[y0:y1, x0:x1].astype(np.float32)
    f[y0:y1, x0:x1] = (reg + (rgb - reg) * a * alfa).astype(np.uint8)


def quebrar(d, texto, fonte, largura):
    linhas, atual = [], ""
    for w in texto.split():
        t = (atual + " " + w).strip()
        if d.textlength(t, font=fonte) > largura and atual:
            linhas.append(atual); atual = w
        else:
            atual = t
    return linhas + [atual]


def destaques(texto):
    """[(palavra, dourada)]: palavra toda em MAIÚSCULA (2+ letras) é a palavra-chave do gancho."""
    saida = []
    for w in texto.split():
        letras = re.sub(r"[^\wÀ-ÿ]", "", w)
        saida.append((w, len(letras) >= 2 and letras.isupper()))
    return saida


def texto_destacado(d, pos, palavras, fonte, cor, destaque, **kw):
    """Desenha uma linha centrada em pos, palavra por palavra, com a palavra-chave em outra cor."""
    x = pos[0] - d.textlength(" ".join(w for w, _ in palavras), font=fonte) / 2
    for w, dourada in palavras:
        d.text((x, pos[1]), w, font=fonte, fill=destaque if dourada else cor, anchor="lm", **kw)
        x += d.textlength(w + " ", font=fonte)


def renderizar(s, n, W, H, saida):
    P = s.parte(n)
    blocos, planos, grupos, FIM = linha_do_tempo(s, n, P)
    vert = H > W
    pan = s.camera == "pan"
    if not pan:
        profundidade(P, sorted({p["img"] for p in planos if not os.path.exists(os.path.join(P, "clips", p["img"] + ".mp4"))}))

    cache = {}
    def fonte(i):
        if i not in cache:
            pl = planos[i]
            clip = os.path.join(P, "clips", pl["img"] + ".mp4")
            if os.path.exists(clip):
                cache[i] = Clipe(clip, pl["e"] - pl["s"] + XF, W, H)
            else:
                cache[i] = (Panoramica if pan else Parada)(P, pl["img"], i, W, H)
            for k in [k for k in cache if k < i - 1]:
                del cache[k]
        return cache[i]

    def quadro_plano(i, t):
        pl = planos[i]
        return fonte(i).quadro(min(1, max(0, (t - pl["s"] + XF / 2) / (pl["e"] - pl["s"] + XF))))

    # poeira de luz e vinheta
    rng = np.random.default_rng(3); poeira = rng.random((70, 4)); sprites = {}
    def sprite(r):
        if r not in sprites:
            y, x = np.mgrid[-r * 2:r * 2 + 1, -r * 2:r * 2 + 1]
            sprites[r] = np.exp(-(x * x + y * y) / (r * r))[..., None] * np.array([255, 214, 150], np.float32)
        return sprites[r]
    def com_poeira(f, t):
        for x0, y0, tam, fase in poeira:
            r = 2 + int(tam * 5)
            x = int((x0 * W + math.sin(t * 0.4 + fase * 9) * 40 + t * 9 * (tam - 0.3)) % W)
            y = int((y0 * H - t * (8 + 22 * tam)) % H)
            a = 0.16 + 0.22 * (0.5 + 0.5 * math.sin(t * 1.7 + fase * 20))
            k = sprite(r); h = k.shape[0] // 2
            if h <= x < W - h - 1 and h <= y < H - h - 1:
                reg = f[y - h:y + h + 1, x - h:x + h + 1]
                f[y - h:y + h + 1, x - h:x + h + 1] = np.clip(reg + k * a, 0, 255).astype(np.uint8)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vin = 1 - 0.34 * np.clip((((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.68)) ** 2), 0, 1)
    vin *= 1 - 0.38 * np.clip((yy - H * 0.58) / (H * 0.42), 0, 1)
    vin *= 1 - 0.30 * np.clip((H * 0.16 - yy) / (H * 0.16), 0, 1)
    vin = np.dstack([vin] * 3)

    # textos
    M = int(W * 0.05); TOPO = int(H * (0.055 if vert else 0.06)); sm = 40 if vert else 36
    def cam_ref(ref):
        def fn(d):
            f = F("segoeuib.ttf", sm); t = ref.upper(); w = d.textlength(t, font=f)
            d.rounded_rectangle([M, TOPO, M + w + 48, TOPO + sm * 1.9], 14, fill=(24, 16, 8, 215))
            d.rectangle([M, TOPO + 10, M + 6, TOPO + sm * 1.9 - 10], fill=GOLD)
            d.text((M + 26, TOPO + sm * 0.95), t, font=f, fill=WHITE, anchor="lm")
        return camada(fn, W, H)
    def cam_arroba():
        def fn(d):
            f = F("segoeuib.ttf", int(sm * 0.7))
            if vert:
                d.text((M, TOPO + sm * 2.45), "@reencontroemfamilia", font=f, fill=(255, 250, 240, 190), anchor="lm")
            else:
                d.text((W - M, TOPO + sm * 0.95), "@reencontroemfamilia", font=f, fill=(255, 250, 240, 190), anchor="rm")
        return camada(fn, W, H)
    def cam_titulo(chamada, titulo, gancho=False):
        def fn(d):
            cy = int(H * (0.43 if vert else 0.40))
            fk = F("segoeuib.ttf", 36)
            ft = F_gancho(84 if vert else 80) if gancho else F("georgiab.ttf", 92 if vert else 86)
            kw = d.textlength(chamada, font=fk)
            d.rounded_rectangle([W / 2 - kw / 2 - 22, cy - 62, W / 2 + kw / 2 + 22, cy - 6], 10, fill=(30, 20, 8, 205))
            d.text((W / 2, cy - 34), chamada, font=fk, fill=GOLD, anchor="mm")
            for i, l in enumerate(quebrar(d, titulo, ft, W * 0.86)):
                texto_destacado(d, (W / 2, cy + 60 + i * 112), destaques(l), ft, WHITE, GOLD,
                                stroke_width=2, stroke_fill=(20, 12, 4, 200))
        return camada(fn, W, H)
    tam_leg = 82 if vert else 58; y_leg = int(H * (0.72 if vert else 0.86))
    def cam_legenda(gi, atual):
        g = grupos[gi]
        def fn(d):
            f = F("segoeuib.ttf", tam_leg); toks = [w for w, _, _ in g]
            linhas, linha = [], []
            for i in range(len(toks)):
                if linha and d.textlength(" ".join(toks[j] for j in linha + [i]), font=f) > W * 0.86:
                    linhas.append(linha); linha = []
                linha.append(i)
            linhas.append(linha)
            for li, ln in enumerate(linhas):
                x = W / 2 - d.textlength(" ".join(toks[j] for j in ln), font=f) / 2
                for j in ln:
                    if j <= atual:
                        d.text((x, y_leg + li * tam_leg * 1.2), toks[j], font=f, fill=GOLD if j == atual else WHITE,
                               anchor="lm", stroke_width=5, stroke_fill=(15, 9, 3, 255))
                    x += d.textlength(toks[j] + " ", font=f)
        return camada(fn, W, H)
    chamada_final, linha_final = s.final(n)
    comenta = s.comenta(n)
    def cam_final():
        def fn(d):
            cy = int(H * 0.30)
            d.text((W / 2, cy), "REENCONTRO EM FAMÍLIA", font=F("segoeuib.ttf", 44), fill=GOLD, anchor="mm")
            ft = F("georgiab.ttf", 66)
            linhas = quebrar(d, chamada_final, ft, W * 0.84)
            for i, l in enumerate(linhas):
                d.text((W / 2, cy + 110 + i * 84), l, font=ft, fill=WHITE, anchor="mm")
            y = cy + 110 + len(linhas) * 84 + 60
            d.text((W / 2, y), linha_final, font=F("georgiai.ttf", 46), fill=WHITE, anchor="mm")
            if comenta:   # pedido de comentário de uma palavra: é o que mais puxa comentário no Short
                y += 100
                texto_destacado(d, (W / 2, y), [("Comenta", False), (comenta.upper(), True)], F("segoeuib.ttf", 62), WHITE, GOLD)
            d.text((W / 2, y + 100), "Siga @reencontroemfamilia", font=F("segoeuib.ttf", 48), fill=WHITE, anchor="mm")
            d.text((W / 2, y + 170), "Imagens e voz geradas com IA", font=F("segoeui.ttf", 30), fill=(255, 250, 240, 200), anchor="mm")
        return camada(fn, W, H)

    def cam_quem(nome):   # novela: nome de quem fala, logo acima da legenda
        def fn(d):
            f = F("segoeuib.ttf", 40); w = d.textlength(nome, font=f)
            y = y_leg - 110
            d.rounded_rectangle([W / 2 - w / 2 - 28, y - 30, W / 2 + w / 2 + 28, y + 30], 12, fill=(24, 16, 8, 220))
            d.rectangle([W / 2 - w / 2 - 28, y + 26, W / 2 + w / 2 + 28, y + 30], fill=GOLD)
            d.text((W / 2, y), nome, font=f, fill=GOLD, anchor="mm")
        return camada(fn, W, H)
    quem = {b["b"]: cam_quem(b["quem"].upper()) for b in blocos if b["quem"]}
    refs = {b["b"]: cam_ref(b["ref"]) for b in blocos}
    chamada1 = f"{s.titulo.upper()} · PARTE {n} DE {s.total}" if s.total > 1 else s.titulo.upper()
    gancho = s.gancho(n)
    if gancho:   # o primeiro quadro é a capa no feed: frase do gancho já visível, sem entrar aos poucos
        blocos[0]["titulo"] = gancho
    titulos = {b["b"]: cam_titulo(chamada1 if i == 0 else b["ref"].upper(), b["titulo"], gancho=bool(gancho) and i == 0)
               for i, b in enumerate(blocos) if b["titulo"]}
    ARROBA, FINAL = cam_arroba(), cam_final()
    legendas = {}

    mudo = saida + ".mudo.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", mudo], stdin=subprocess.PIPE)
    si, total = 0, int(FIM * FPS)
    for q in range(total):
        t = q / FPS
        while si < len(planos) - 1 and t >= planos[si]["e"]:
            si += 1
        f = quadro_plano(si, t)
        e, s0 = planos[si]["e"], planos[si]["s"]
        if si < len(planos) - 1 and t > e - XF / 2:
            a = (t - (e - XF / 2)) / XF
            f = cv2.addWeighted(f, 1 - a, quadro_plano(si + 1, t), a, 0)
        elif si > 0 and t < s0 + XF / 2:
            a = 0.5 + (t - s0) / XF
            f = cv2.addWeighted(quadro_plano(si - 1, t), 1 - a, f, a, 0)
        f = (f * vin).astype(np.uint8)
        com_poeira(f, t)
        if t > FIM - CAUDA:
            a = min(1, (t - (FIM - CAUDA)) / 0.6)
            f = (f * (1 - 0.55 * a)).astype(np.uint8)
            por(f, FINAL, a)
        else:
            atuais = [b for b in blocos if b["s"] <= t + 0.4]
            b = atuais[-1] if atuais else blocos[0]
            rel = t - b["s"] + 0.4
            por(f, refs[b["b"]], min(1, rel / 0.3))
            por(f, ARROBA)
            if b["b"] in quem and 0 <= t - b["s"] <= b["d"] + 0.3:
                por(f, quem[b["b"]], min(1, (t - b["s"] + 0.2) / 0.3))
            if gancho and b is blocos[0]:
                if rel < GANCHO_SEG:
                    por(f, titulos[b["b"]], min(1, (GANCHO_SEG - rel) / 0.35))
            elif b["b"] in titulos and rel < 3.2:
                por(f, titulos[b["b"]], min(1, rel / 0.35, (3.2 - rel) / 0.35), int(30 * max(0, 1 - rel / 0.4)))
            gi = None
            for i, g in enumerate(grupos):
                if g[0][1] - 0.05 <= t:
                    gi = i
            if gi is not None and t < grupos[gi][-1][2] + 0.5:
                atual = max([j for j, w in enumerate(grupos[gi]) if w[1] - 0.05 <= t] or [0])
                if (gi, atual) not in legendas:
                    legendas[(gi, atual)] = cam_legenda(gi, atual)
                por(f, legendas[(gi, atual)])
        if q < 10 and not gancho:   # com gancho o quadro 0 já é a imagem cheia (vira a capa no feed)
            f = (f * (q / 10)).astype(np.uint8)
        enc.stdin.write(f.tobytes())
        if q % 300 == 0:
            print("quadro", q, "de", total, flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError("ffmpeg falhou ao gravar o vídeo")

    # áudio: blocos nos seus tempos + música bem baixa que sobe no final (+ ambiente por cena, se a série pedir)
    ent = ["-i", mudo]
    for b in blocos:
        ent += ["-i", b["wav"]]
    ent += ["-stream_loop", "-1", "-i", s.musica]
    amb = saida + ".ambiente.wav" if s.ambiente else None
    if amb:
        creditos = sons.trilha(s.cenas(n), planos, FIM, amb)
        ent += ["-i", amb]
        with open(os.path.join(P, "creditos_sons.txt"), "w", encoding="utf-8") as fh:   # vai na descrição do post
            fh.write("\n".join(creditos))
    fc = "".join(f"[{i + 1}:a]aresample=48000,adelay={int(b['s'] * 1000)}:all=1[n{i}];" for i, b in enumerate(blocos))
    fc += "".join(f"[n{i}]" for i in range(len(blocos))) + \
        f"amix=inputs={len(blocos)}:normalize=0,apad,atrim=0:{FIM:.2f},loudnorm=I={VOZ_LUFS}:TP=-1.5:LRA=9,aresample=48000[voz];"
    sobe = FIM - CAUDA - 6
    fc += (f"[{len(blocos) + 1}:a]aresample=48000,atrim=0:{FIM:.2f},loudnorm=I={MUSICA_LUFS}:TP=-6,aresample=48000,"
           f"volume='if(gt(t,{sobe:.2f}),min(2.2,1+(t-{sobe:.2f})*0.25),1)':eval=frame,afade=t=in:d=1.2,afade=t=out:st={FIM - 2:.2f}:d=2[mus];")
    if amb:   # o ambiente abaixa sozinho quando o narrador fala e volta nas pausas
        fc += (f"[voz]asplit=2[voz][chave];[{len(blocos) + 2}:a]aresample=48000,volume={AMBIENTE_DB}dB[amb0];"
               "[amb0][chave]sidechaincompress=threshold=0.04:ratio=3:attack=40:release=700[amb];"
               "[voz][mus][amb]amix=inputs=3:normalize=0,alimiter=limit=0.95[a]")
    else:
        fc += "[voz][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]"
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + ent + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-t", f"{FIM:.2f}", "-movflags", "+faststart", saida], check=True)
    os.remove(mudo)
    if amb:
        os.remove(amb)
    nivelar(saida)
    print(f"render: {saida} ({FIM:.2f} s)", flush=True)
    return FIM


def nivelar(saida, alvo=-14.0, folga=0.5, max_ganho=4.0):
    """Ganho final do vídeo até o alvo de volume (LUFS) sem mexer na mistura voz/música.
    Necessário com ritmo calmo: mais pausas = mais trechos só de música = média mais baixa."""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", saida, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    medidas = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    if not medidas or float(medidas[-1]) >= alvo - folga:
        return
    ganho = min(max_ganho, alvo - float(medidas[-1]))
    tmp = saida + ".nivel.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", saida, "-af", f"volume={ganho:.2f}dB,alimiter=limit=0.95",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, saida)
    print(f"volume: {medidas[-1]} LUFS -> +{ganho:.1f} dB", flush=True)


def _tempo_srt(seg):
    ms = int(round(seg * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(grupos):
    """Legendas em SRT com os mesmos grupos de até 3 palavras que aparecem no vídeo."""
    linhas = []
    for i, g in enumerate(grupos, 1):
        linhas += [str(i), f"{_tempo_srt(g[0][1])} --> {_tempo_srt(g[-1][2])}", " ".join(w for w, _, _ in g), ""]
    return "\n".join(linhas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("serie"); ap.add_argument("parte", type=int); ap.add_argument("--formatos", default="vertical")
    ap.add_argument("--srt", help="só grava as legendas (SRT) neste arquivo, sem renderizar")
    a = ap.parse_args()
    s = Serie.abrir(a.serie)
    if a.srt:
        grupos = linha_do_tempo(s, a.parte, s.parte(a.parte))[2]
        with open(a.srt, "w", encoding="utf-8") as fh:
            fh.write(srt(grupos))
        print(f"legendas: {a.srt} ({len(grupos)} trechos)", flush=True)
        return
    for nome in a.formatos.split(","):
        W, H = (1080, 1920) if nome == "vertical" else (1920, 1080)
        renderizar(s, a.parte, W, H, os.path.join(s.parte(a.parte), f"{s.slug}_parte{a.parte}_{nome}.mp4"))


if __name__ == "__main__":
    main()
