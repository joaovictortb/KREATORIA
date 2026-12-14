import sys
# Conta palavras de cada narração e estima a duração pelo ritmo do Reel Rute v3.3 (35,6 s).
ref_txt = ("Ela podia ter voltado pra casa. Escolheu ficar. Noemi voltava pra sua terra, sem marido e sem os filhos. "
           "A nora, Rute, não aceitou se despedir. Aonde quer que tu fores, irei eu, e onde quer que pousares, ali pousarei eu; "
           "o teu povo é o meu povo, o teu Deus é o meu Deus. Rute não ficou pelo que tinha. Ficou por amor. "
           "E Deus honrou essa fidelidade. Marque alguém que é família pra você. De sangue ou de coração.")
ref_s = 35.6
wps = len(ref_txt.split()) / ref_s
print("referencia: %d palavras em %.1fs = %.2f palavras/s" % (len(ref_txt.split()), ref_s, wps))
with open(sys.argv[1], encoding="utf-8") as f:
    for line in f:
        if "|" not in line:
            continue
        nome, txt = line.split("|", 1)
        w = len(txt.split())
        print("%-28s %3d palavras  ~%.1fs" % (nome.strip(), w, w / wps))
