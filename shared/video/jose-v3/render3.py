# -*- coding: utf-8 -*-
"""python render.py v|h out.mp4 [blocos ex: 4] [--ai]  -> video com paralaxe de profundidade, clipes LTX (clips/),
legenda palavra a palavra, referencia no canto superior esquerdo, narracao + musica baixa."""
import os, sys, json, re, subprocess, math
from difflib import SequenceMatcher
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
O = sys.argv[1]; OUT = sys.argv[2]
PJ = None
PART = int(sys.argv[3])
SEL = {1: [1, 2, 3, 4], 2: [5, 6, 7, 8], 3: [9, 10, 11, 12, 13]}[PART]
PROTO = bool(PJ)
W, H = (1080, 1920) if O == 'v' else (1920, 1080)
FPS = 30
MUS = r"C:\Users\João\agentes\os-xilas\shared\frameforge-projects\jose-egito\musica\Sad_Trio.mp3"
B = json.load(open(D + r"\blocos.json", encoding='utf8'))
ASR = json.load(open(D + r"\asr.json", encoding='utf8'))
GOLD = (240, 196, 106, 255); WHITE = (255, 250, 240, 255)

def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout)

def F(name, s):
    return ImageFont.truetype('C:/Windows/Fonts/' + name, s)

norm = lambda w: re.sub(r'\W+', '', w.lower())

def align(text, heard, total):
    sw = text.split()
    a = [norm(w) for w in sw]; b = [norm(h[0]) for h in heard]
    t = [None] * len(a)
    for blk in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            t[blk.a + k] = (heard[blk.b + k][1], heard[blk.b + k][2])
    i = 0
    while i < len(a):
        if t[i] is not None:
            i += 1; continue
        j = i
        while j < len(a) and t[j] is None:
            j += 1
        lo = t[i - 1][1] if i else 0.0
        hi = t[j][0] if j < len(a) else total
        step = max(0.05, hi - lo) / (j - i)
        for k in range(i, j):
            t[k] = (lo + step * (k - i), lo + step * (k - i + 1))
        i = j
    return [(w, s, e) for w, (s, e) in zip(sw, t)]

# ---------- linha do tempo ----------
GAP = 0.35
t0 = 0.4
blocks, shots, words = [], [], []
SHOTS = json.load(open(D + r"\shots.json", encoding='utf8'))
for n in SEL:
    mp3 = os.path.join(D, PJ['mp3']) if PJ else D + r"\voz\v%02d.mp3" % n
    d = dur(mp3)
    if PJ:
        B[n - 1] = [PJ['text'], PJ['ref'], PJ['title']]; ASR[str(n)] = PJ['asr']
    blocks.append(dict(n=n, s=t0, d=d, mp3=mp3, ref=B[n - 1][1], title=B[n - 1][2]))
    ws = align(B[n - 1][0], ASR[str(n)], d)
    mx = 3 if O == 'v' else 6
    cur = []
    for k, (w, s, e) in enumerate(ws):
        cur.append((w, t0 + s, t0 + e))
        if len(cur) >= mx or (re.search(r'[.!?]$', w)) or (re.search(r'[,;:]$', w) and len(cur) >= 2) or k == len(ws) - 1:
            words.append(cur); cur = []
    if PJ:
        st = [t0 + ws[k][1] - 0.15 for _, k in PJ['shots']] + [t0 + d + GAP]
        st[0] = t0
        shots += [dict(img=name, s=st[i], e=st[i + 1]) for i, (name, _) in enumerate(PJ['shots'])]
        t0 += d + GAP
        continue
    mine = [[x[0], x[1] if x[1].startswith('s4') else '%02d%s' % (n, x[1]), x[2], x[3]] for x in SHOTS if x[0] == n and not (n == 4 and x[1] == 'a')]
    low = [norm(w) for w, _, _ in ws]
    st = []
    for _, code, marker, _p in mine:
        mk = [norm(w) for w in marker.split()]
        if not mk or not st:
            st.append(t0); continue
        k = next(i for i in range(len(low)) if low[i:i + len(mk)] == mk)
        st.append(t0 + ws[k][1] - 0.15)
    st.append(t0 + d + GAP)
    for i, x in enumerate(mine):
        shots.append(dict(img='v_' + x[1], s=st[i], e=st[i + 1]))
    t0 += d + GAP
TAIL = 4.0
shots[0]['s'] = 0.0
END = t0 + TAIL
shots[-1]['e'] = END
XF = 0.45

# ---------- fontes de imagem ----------
class Still:
    def __init__(self, name, idx):
        im = cv2.imread_unicode(D + r"\img\%s.png" % name) if hasattr(cv2, 'imread_unicode') else np.array(Image.open(D + r"\img\%s.png" % name).convert('RGB'))
        s = max(W / im.shape[1], H / im.shape[0]) * 1.0
        self.im = cv2.resize(im, (math.ceil(im.shape[1] * s), math.ceil(im.shape[0] * s)), interpolation=cv2.INTER_LANCZOS4)
        y = (self.im.shape[0] - H) // 2; x = (self.im.shape[1] - W) // 2
        self.im = self.im[y:y + H, x:x + W]
        dp = np.load(D + r"\depth\%s.npy" % name)
        dp = cv2.resize(dp, (math.ceil(dp.shape[1] * max(W / dp.shape[1], H / dp.shape[0])), math.ceil(dp.shape[0] * max(W / dp.shape[1], H / dp.shape[0]))))
        y = (dp.shape[0] - H) // 2; x = (dp.shape[1] - W) // 2
        self.d = cv2.GaussianBlur(dp[y:y + H, x:x + W], (0, 0), 14) - 0.5
        self.gx, self.gy = np.meshgrid(np.arange(W, dtype=np.float32) - W / 2, np.arange(H, dtype=np.float32) - H / 2)
        self.idx = idx
    def frame(self, p, t):
        push = self.idx % 2 == 0
        q = p if push else 1 - p
        z = 1.06 + 0.07 * q + self.d * (0.02 + 0.07 * q)
        side = 1 if self.idx % 4 < 2 else -1
        mx = self.gx / z + W / 2 + side * (p - 0.5) * (14 + 56 * self.d)
        my = self.gy / z + H / 2 + (p - 0.5) * 18 * self.d
        return cv2.remap(self.im, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

class Clip:
    def __init__(self, path, length):
        cap = cv2.VideoCapture(os.path.relpath(path))
        self.fr = []
        while True:
            ok, f = cap.read()
            if not ok:
                break
            f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
            s = max(W / f.shape[1], H / f.shape[0])
            f = cv2.resize(f, (math.ceil(f.shape[1] * s), math.ceil(f.shape[0] * s)), interpolation=cv2.INTER_LANCZOS4)
            y = (f.shape[0] - H) // 2; x = (f.shape[1] - W) // 2
            f = f[y:y + H, x:x + W]
            self.fr.append(cv2.addWeighted(f, 1.35, cv2.GaussianBlur(f, (0, 0), 2), -0.35, 0))
        self.length = length
    def frame(self, p, t):
        # estica o clipe (5 s) para durar o plano inteiro, com interpolacao entre quadros
        n = len(self.fr)
        speed = min(1.0, (n / 24) / self.length)
        x = min(n - 1.001, max(0, p * self.length * speed * 24))
        i = int(x); a = x - i
        return cv2.addWeighted(self.fr[i], 1 - a, self.fr[i + 1], a, 0)

cache = {}
def src(i):
    if i not in cache:
        sh = shots[i]
        clip = D + r"\clips\%s.mp4" % sh['img']
        cache[i] = Clip(clip, sh['e'] - sh['s'] + XF) if os.path.exists(clip) else Still(sh['img'], i)
        for k in [k for k in cache if k < i - 1]:
            del cache[k]
    return cache[i]

def shot_frame(i, t):
    sh = shots[i]
    p = min(1, max(0, (t - sh['s'] + XF / 2) / (sh['e'] - sh['s'] + XF)))
    return src(i).frame(p, t)

# ---------- poeira de luz, vinheta ----------
rng = np.random.default_rng(3)
dust = rng.random((70, 4))
spr = {}
def sprite(r):
    if r not in spr:
        y, x = np.mgrid[-r * 2:r * 2 + 1, -r * 2:r * 2 + 1]
        spr[r] = np.exp(-(x * x + y * y) / (r * r))[..., None] * np.array([255, 214, 150], np.float32)
    return spr[r]

def add_dust(f, t):
    for x0, y0, s, ph in dust:
        r = 2 + int(s * 5)
        x = int((x0 * W + math.sin(t * 0.4 + ph * 9) * 40 + t * 9 * (s - 0.3)) % W)
        y = int((y0 * H - t * (8 + 22 * s)) % H)
        a = 0.16 + 0.22 * (0.5 + 0.5 * math.sin(t * 1.7 + ph * 20))
        k = sprite(r); h = k.shape[0] // 2
        if h <= x < W - h - 1 and h <= y < H - h - 1:
            reg = f[y - h:y + h + 1, x - h:x + h + 1]
            f[y - h:y + h + 1, x - h:x + h + 1] = np.clip(reg + k * a, 0, 255).astype(np.uint8)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - 0.34 * np.clip((((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.68)) ** 2), 0, 1)
vig *= 1 - 0.38 * np.clip((yy - H * 0.58) / (H * 0.42), 0, 1)
vig *= 1 - 0.30 * np.clip((H * 0.16 - yy) / (H * 0.16), 0, 1)
vig = np.dstack([vig] * 3)

# ---------- textos ----------
def layer(draw_fn):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(im), im)
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 210), (0, 0), im.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    sh.alpha_composite(im)
    box = sh.getbbox()
    if not box:
        return None
    a = np.array(sh.crop(box), np.float32)
    return box, a[..., :3], a[..., 3:] / 255

def put(f, lay, alpha=1.0, dy=0):
    if lay is None or alpha <= 0:
        return
    (x0, y0, x1, y1), rgb, a = lay
    y0 += dy; y1 += dy
    if y1 > H:
        return
    reg = f[y0:y1, x0:x1].astype(np.float32)
    f[y0:y1, x0:x1] = (reg + (rgb - reg) * a * alpha).astype(np.uint8)

def wrap(d, text, font, mw):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) > mw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    return lines + [cur]

M = int(W * 0.05); TOP = int(H * (0.055 if O == 'v' else 0.06))
sm = 40 if O == 'v' else 36

def ref_layer(ref):
    def fn(d, im):
        f = F('segoeuib.ttf', sm); t = ref.upper(); w = d.textlength(t, font=f)
        d.rounded_rectangle([M, TOP, M + w + 48, TOP + sm * 1.9], 14, fill=(24, 16, 8, 215))
        d.rectangle([M, TOP + 10, M + 6, TOP + sm * 1.9 - 10], fill=GOLD)
        d.text((M + 26, TOP + sm * 0.95), t, font=f, fill=WHITE, anchor='lm')
    return layer(fn)

def handle_layer():
    def fn(d, im):
        f = F('segoeuib.ttf', int(sm * 0.7))
        if O == 'v':
            d.text((M, TOP + sm * 2.45), '@reencontroemfamilia', font=f, fill=(255, 250, 240, 190), anchor='lm')
        else:
            d.text((W - M, TOP + sm * 0.95), '@reencontroemfamilia', font=f, fill=(255, 250, 240, 190), anchor='rm')
    return layer(fn)

def title_layer(kicker, title):
    def fn(d, im):
        cy = int(H * (0.43 if O == 'v' else 0.40))
        fk = F('segoeuib.ttf', 36); ft = F('georgiab.ttf', 92 if O == 'v' else 86)
        lines = wrap(d, title, ft, W * 0.86)
        kw = d.textlength(kicker, font=fk)
        d.rounded_rectangle([W / 2 - kw / 2 - 22, cy - 62, W / 2 + kw / 2 + 22, cy - 6], 10, fill=(30, 20, 8, 205))
        d.text((W / 2, cy - 34), kicker, font=fk, fill=GOLD, anchor='mm')
        for i, l in enumerate(lines):
            d.text((W / 2, cy + 60 + i * 112), l, font=ft, fill=WHITE, anchor='mm', stroke_width=2, stroke_fill=(20, 12, 4, 200))
    return layer(fn)

cap_size = 82 if O == 'v' else 58
cap_y = int(H * (0.72 if O == 'v' else 0.86))

def cap_layer(gi, cur):
    g = words[gi]
    def fn(d, im):
        f = F('segoeuib.ttf', cap_size)
        toks = [w for w, _, _ in g]
        lines, line = [], []
        for i, w in enumerate(toks):
            if line and d.textlength(' '.join(toks[j] for j in line + [i]), font=f) > W * 0.86:
                lines.append(line); line = []
            line.append(i)
        lines.append(line)
        for li, ln in enumerate(lines):
            x = W / 2 - d.textlength(' '.join(toks[j] for j in ln), font=f) / 2
            for j in ln:
                if j <= cur:
                    d.text((x, cap_y + li * cap_size * 1.2), toks[j], font=f, fill=GOLD if j == cur else WHITE, anchor='lm', stroke_width=5, stroke_fill=(15, 9, 3, 255))
                x += d.textlength(toks[j] + ' ', font=f)
    return layer(fn)

END_TXT = {1: ('O que aconteceu com a túnica de José?', 'Continua na Parte 2'),
           2: ('O sonho de Faraó que mudou tudo', 'Continua na Parte 3'),
           3: ('“Deus o intentou para bem.”', 'Gênesis 50:20')}


def end_layer():
    def fn(d, im):
        cy = int(H * 0.30)
        d.text((W / 2, cy), 'REENCONTRO EM FAMÍLIA', font=F('segoeuib.ttf', 44), fill=GOLD, anchor='mm')
        ft = F('georgiab.ttf', 66)
        lines = wrap(d, END_TXT[PART][0], ft, W * 0.84)
        for i, l in enumerate(lines):
            d.text((W / 2, cy + 110 + i * 84), l, font=ft, fill=WHITE, anchor='mm')
        y = cy + 110 + len(lines) * 84 + 60
        d.text((W / 2, y), END_TXT[PART][1], font=F('georgiai.ttf', 46), fill=WHITE, anchor='mm')
        d.text((W / 2, y + 110), 'Siga @reencontroemfamilia', font=F('segoeuib.ttf', 48), fill=WHITE, anchor='mm')
        d.text((W / 2, y + 180), 'Imagens e voz geradas com IA', font=F('segoeui.ttf', 30), fill=(255, 250, 240, 200), anchor='mm')
    return layer(fn)


refs = {b['n']: ref_layer(b['ref'] or ('Gênesis 37–50' if b['n'] == 1 else 'Gênesis 50:20')) for b in blocks}
KICK = {SEL[0]: 'JOSÉ DO EGITO · PARTE %d DE 3' % PART}
titles = {}
for b in blocks:
    tt = {1: 'O menino sonhador', 13: ''}.get(b['n'], b['title'])
    if tt:
        titles[b['n']] = title_layer(KICK.get(b['n'], (b['ref'] or '').upper()), tt)
HANDLE = handle_layer(); ENDL = end_layer()
caps = {}
veil = None

# ---------- render ----------
silent = OUT + '.silent.mp4'
enc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', silent], stdin=subprocess.PIPE)
si = 0
total = int(END * FPS)
for n in range(total):
    t = n / FPS
    while si < len(shots) - 1 and t >= shots[si]['e']:
        si += 1
    f = shot_frame(si, t)
    # fusao entre planos
    e = shots[si]['e']; s = shots[si]['s']
    if si < len(shots) - 1 and t > e - XF / 2:
        a = (t - (e - XF / 2)) / XF
        f = cv2.addWeighted(f, 1 - a, shot_frame(si + 1, t), a, 0)
    elif si > 0 and t < s + XF / 2:
        a = 0.5 + (t - s) / XF
        f = cv2.addWeighted(shot_frame(si - 1, t), 1 - a, f, a, 0)
    f = (f * vig).astype(np.uint8)
    add_dust(f, t)
    ending = not PROTO and t > END - TAIL
    if ending:
        a = min(1, (t - (END - TAIL)) / 0.6)
        f = (f * (1 - 0.55 * a)).astype(np.uint8)
        put(f, ENDL, a)
    else:
        b = [b for b in blocks if b['s'] <= t + 0.4]
        b = b[-1] if b else blocks[0]
        rel = t - b['s'] + 0.4
        put(f, refs[b['n']], min(1, rel / 0.3))
        put(f, HANDLE)
        if b['n'] in titles and rel < 3.2 :
            put(f, titles[b['n']], min(1, rel / 0.35, (3.2 - rel) / 0.35), int(30 * max(0, 1 - rel / 0.4)))
        gi = None
        for i, g in enumerate(words):
            if g[0][1] - 0.05 <= t:
                gi = i
        if gi is not None and t < words[gi][-1][2] + 0.5:
            cur = max([j for j, w in enumerate(words[gi]) if w[1] - 0.05 <= t] or [0])
            if (gi, cur) not in caps:
                caps[(gi, cur)] = cap_layer(gi, cur)
            put(f, caps[(gi, cur)])
    if n < 10:
        f = (f * (n / 10)).astype(np.uint8)
    enc.stdin.write(f.tobytes())
    if n % 300 == 0:
        print('quadro', n, '/', total, flush=True)
enc.stdin.close(); enc.wait()

# ---------- audio ----------
inp = ['-i', silent]
for b in blocks:
    inp += ['-i', b['mp3']]
inp += ['-stream_loop', '-1', '-i', MUS]
fc = ''.join('[%d:a]aresample=48000,adelay=%d:all=1[n%d];' % (i + 1, int(b['s'] * 1000), i) for i, b in enumerate(blocks))
fc += ''.join('[n%d]' % i for i in range(len(blocks))) + 'amix=inputs=%d:normalize=0,apad,atrim=0:%.2f,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000[voz];' % (len(blocks), END)
up = END - TAIL - 6
# musica bem baixa sob a voz, sobe um pouco no final (convite)
fc += "[%d:a]aresample=48000,atrim=0:%.2f,loudnorm=I=-30:TP=-6,aresample=48000,volume='if(gt(t,%.2f),min(2.2,1+(t-%.2f)*0.25),1)':eval=frame,afade=t=in:d=1.2,afade=t=out:st=%.2f:d=2[mus];" % (len(blocks) + 1, END, up, up, END - 2)
fc += '[voz][mus]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]'
subprocess.run(['ffmpeg', '-y', '-v', 'error'] + inp + ['-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-t', '%.2f' % END, '-movflags', '+faststart', OUT], check=True)
os.remove(silent)
print('DONE', OUT, round(END, 1))
