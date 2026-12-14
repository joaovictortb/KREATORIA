import asyncio, edge_tts, json, subprocess, os
V = {'L': 'pt-BR-AntonioNeural', 'B': 'pt-BR-ThalitaNeural', 'P': 'pt-BR-FranciscaNeural'}
lines = [
    (1, 'B', 0.8, 'Tá escrevendo pro Papai Noel?'),
    (1, 'L', 3.6, 'Esse ano eu também sou Papai Noel.'),
    (2, 'L', 0.4, 'Uma caneca pra mãe, uma lanterna pro pai...'),
    (2, 'B', 3.6, 'O meu pode ser roxo?'),
    (2, 'L', 5.7, 'Ô, Bia! É surpresa!'),
    (3, 'L', 0.8, 'Se eu comprar esse, só dá pra um.'),
    (3, 'B', 4.5, 'Põe a minha junto.'),
    (4, 'P', 0.4, 'Já olhou no Nerdão das Ofertas?'),
    (4, 'L', 5.0, 'Ó, Bia... tem roxo!'),
    (5, 'B', 0.8, 'Seu segredo tá guardado, Papai Noel.'),
]
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(base, 'public', 'audio'), exist_ok=True)

async def main():
    out = []
    for i, (s, c, t, txt) in enumerate(lines):
        rel = f'audio/s{s}_{i}.mp3'
        f = os.path.join(base, 'public', rel)
        await edge_tts.Communicate(txt, V[c], rate='+15%', pitch='+8Hz' if c == 'B' else '+0Hz').save(f)
        d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode().strip())
        out.append(dict(scene=s, file=rel, start=t, dur=round(d, 2), text=txt))
        print(rel, t, round(d, 2), round(t + d, 2))
    json.dump(out, open(os.path.join(base, 'public', 'voices.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

asyncio.run(main())
