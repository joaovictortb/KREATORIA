# adapta o render do Jose para o Salmo 91 (capa no 1o quadro, sem fade do preto, tela final propria)
import os, re
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'render.py')
s = open(p, encoding='utf8').read()


def sub(old, new):
    global s
    assert old in s, old
    s = s.replace(old, new, 1)


sub("PART = int(sys.argv[3])\nSEL = {1: [1, 2, 3, 4], 2: [5, 6, 7, 8], 3: [9, 10, 11, 12, 13]}[PART]\n",
    "SEL = [1, 2, 3, 4, 5, 6, 7, 8, 9]\n")
sub("GAP = 0.35", "GAP = 0.2")
sub("TAIL = 4.0", "TAIL = 3.0")
sub("x[1] if x[1].startswith('s4') else '%02d%s' % (n, x[1])", "'%02d%s' % (n, x[1])")
sub(" and not (n == 4 and x[1] == 'a')", "")
a = s.index("END_TXT = {")
b = s.index("def end_layer")
s = s[:a] + "END_TXT = ('Salmo 91: envie para alguém da sua família', 'Escreva AMÉM nos comentários')\n\n\n" + s[b:]
s = s.replace("END_TXT[PART]", "END_TXT")
a = s.index("refs = {b['n']")
b = s.index("HANDLE = handle_layer()")
s = s[:a] + """refs = {b['n']: ref_layer(b['ref']) for b in blocks}
titles = {1: title_layer('ORAÇÃO DE PROTEÇÃO', 'Salmo 91')}
""" + s[b:]
sub("put(f, refs[b['n']], min(1, rel / 0.3))", "put(f, refs[b['n']], 1 if b['n'] == 1 else min(1, rel / 0.3))")
sub("put(f, titles[b['n']], min(1, rel / 0.35, (3.2 - rel) / 0.35), int(30 * max(0, 1 - rel / 0.4)))",
    "put(f, titles[b['n']], min(1, (3.2 - rel) / 0.35))")
sub("    if n < 10:\n        f = (f * (n / 10)).astype(np.uint8)\n", "")
# as legendas esperam o titulo sair da frente na capa: nada muda; o 1o plano comeca no quadro 0
open(p, 'w', encoding='utf8').write(s)
print('ok')
