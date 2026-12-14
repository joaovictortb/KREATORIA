# -*- coding: utf-8 -*-
"""Gera gerar_cenas_salmos133.py e finish_salmos133.py a partir dos de Filipenses."""
s = open("gerar_cenas_filipenses.py", encoding="utf-8").read()
a = s.index("CEN_L = [")
b = s.index("]\nfor cid")
new = '''CEN_L = [
 ("sal_b0", "cinematic photograph, two wooden chairs side by side at a rustic kitchen table with two clay cups, soft morning window light, quiet home, 50mm lens, shallow depth of field, film grain, warm muted tones, no people"),
 ("sal_b1", "cinematic photograph, two wooden chairs turned away from each other in a dim room, a half open door, tense quiet atmosphere, late afternoon light, 35mm lens, film grain, muted desaturated tones, no people"),
 ("sal_b2", "cinematic photograph, a long rustic wooden table set with bread, wine and candles for a family meal, warm golden light, seen from above at an angle, 35mm lens, film grain, reverent peaceful mood, no people"),
 ("sal_b3a", "cinematic photograph, a family dining table with one wooden chair pulled out as if inviting someone to sit, steaming bowls, warm golden evening light, 35mm lens, film grain, cozy mood, no people"),
 ("sal_b3b", "cinematic photograph, a smartphone lying on a wooden table beside a coffee cup and an open Bible, warm window light, soft bokeh, 50mm lens, film grain, hopeful mood, no people"),
'''
s = s[:a] + new + s[b:]
s = s.replace("Filipenses 4:6", "Salmos 133:1")
open("gerar_cenas_salmos133.py", "w", encoding="utf-8").write(s)

f = open("finish_filipenses.py", encoding="utf-8").read()
f = f.replace("reel-filipenses-4-6", "reel-salmos-133").replace('ATEMPO_EXTRA = "1.14"', 'ATEMPO_EXTRA = "1.0"')
f = f.replace('["fil_b0", "fil_b1", "fil_b2", "fil_b3a", "fil_b3b"]', '["sal_b0", "sal_b1", "sal_b2", "sal_b3a", "sal_b3b"]')
f = f.replace("Filipenses 4:6", "Salmos 133:1")
a = f.index("    scenes = [")
b = f.index("    scene_imgs")
f = f[:a] + '''    scenes = [
        (0.0, st[1], "Versículo do dia", ["Pra quem ama o irmão,", "mas às vezes", "não aguenta ele."], None, False),
        (st[1], st[2], "E mesmo assim", ["Irmão discute,", "implica, some.", "E faz falta."], None, False),
        (st[2], st[3], "Salmos 133:1 · ARC",
         ["Oh! Quão bom e quão suave", "é que os irmãos", "vivam em união!"], None, True),
        (st[3], b3_split, "União é", ["Voltar pra mesa", "depois da briga."], "Ligar primeiro.", False),
        (b3_split, st[4], "Mesmo com orgulho", ["Mandar mensagem", "primeiro."], None, False),
    ]
''' + f[b:]
a = f.index("    subs_def = [")
b = f.index("    cues = []")
f = f[:a] + '''    subs_def = [
        (0, ["Versículo do dia pra quem ama o irmão,", "mas às vezes não aguenta ele."]),
        (1, ["Irmão discute, implica, some.", "E mesmo assim faz falta."]),
        (2, ["Oh! Quão bom e quão suave", "é que os irmãos vivam em união!"]),
        (3, ["União não é nunca discordar.", "É voltar pra mesa depois da briga. É ligar primeiro.",
             "É mandar mensagem mesmo quando o orgulho diz não."]),
    ]
''' + f[b:]
f = f.replace("Mande para alguém da sua família orar junto com você.", "Mande para aquele irmão ou irmã. De sangue ou de coração.")
f = f.replace("st[3] + b3 * 0.58", "st[3] + b3 * 0.60")
open("finish_salmos133.py", "w", encoding="utf-8").write(f)
print("ok")
