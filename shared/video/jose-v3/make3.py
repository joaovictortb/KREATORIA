# gera render3.py a partir do render.py aprovado: 3 partes verticais, uma imagem por trecho da fala
src = open('render.py', encoding='utf8').read()


def rep(a, b):
    global src
    assert src.count(a) == 1, a
    src = src.replace(a, b)


rep("PJ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), sys.argv[3]), encoding='utf8')) if len(sys.argv) > 3 else None\nSEL = [4] if PJ else list(range(1, 14))\n",
    "PJ = None\nPART = int(sys.argv[3])\nSEL = {1: [1, 2, 3, 4], 2: [5, 6, 7, 8], 3: [9, 10, 11, 12, 13]}[PART]\n")

# planos pela frase
a = src.index("    # troca de imagem na pausa mais perto do meio")
b = src.index("    t0 += d + GAP\nTAIL")
src = src[:a] + '''    mine = [[x[0], x[1] if x[1].startswith('s4') else '%02d%s' % (n, x[1]), x[2], x[3]] for x in SHOTS if x[0] == n and not (n == 4 and x[1] == 'a')]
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
''' + src[b:]
rep("TAIL = 1.2 if PROTO else 5.0", "TAIL = 4.0")
rep("blocks, shots, words = [], [], []", "blocks, shots, words = [], [], []\nSHOTS = json.load(open(D + r\"\\shots.json\", encoding='utf8'))")

# titulos e final de cada parte
rep("KICK = {1: 'A HISTÓRIA DE', 13: 'E VOCÊ?'}", "KICK = {SEL[0]: 'JOSÉ DO EGITO · PARTE %d DE 3' % PART}")
rep("    tt = {1: 'José do Egito'}.get(b['n'], b['title'])",
    "    tt = {1: 'O menino sonhador', 13: ''}.get(b['n'], b['title'])")
rep("title_layer(KICK.get(b['n'], b['ref'].upper()), tt)", "title_layer(KICK.get(b['n'], (b['ref'] or '').upper()), tt)")
a = src.index("def end_layer():")
b = src.index("refs = {b['n']")
src = src[:a] + '''END_TXT = {1: ('O que aconteceu com a túnica de José?', 'Continua na Parte 2'),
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


''' + src[b:]
rep("and b['n'] != 13:", ":")
open('render3.py', 'w', encoding='utf8').write(src)
print('ok')
