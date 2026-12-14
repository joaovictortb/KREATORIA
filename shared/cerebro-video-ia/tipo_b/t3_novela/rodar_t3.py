"""T3 do Tipo B (protótipo novela, aprovado pelo João 11/12): anima as cenas da rute-novela p1 com Wan 2.2 TI2V-5B (FastWan).
Saída: rute-novela/p1/clips_wan/cenaNN_v.mp4. Respeita a trava da GPU. Pula cena que já tem clipe.
Uso: python rodar_t3.py [n ...]"""
import json, os, subprocess, sys, time
R = r"D:\agentes\os-xilas\studio-1445b283\reencontro"
sys.path.insert(0, R)
from estudio.gpu import trava_gpu

AQUI = os.path.dirname(os.path.abspath(__file__))
WAN = r"D:\Programas\Wan2GP"
PY = os.path.join(WAN, ".venv", "Scripts", "python.exe")
P = os.path.join(R, "rute-novela", "p1")
OUT = os.path.join(P, "clips_wan")
NEG = ("blurry, distorted face, deformed hands, extra fingers, morphing, flicker, modern clothing, text, "
       "watermark, subtitles, cartoon, fast motion, camera shake")
MOVE = ("subtle natural motion: robes and veils move gently in the wind, dust drifts in the light, people breathe "
        "and blink, slow cinematic push-in, camera steady")
ESTILO = "Cinematic, epic biblical painting style, ancient Israel."

cenas = json.load(open(os.path.join(R, "rute-novela", "cenas_p1.json"), encoding="utf-8"))["cenas"]
alvo = sys.argv[1:] or sorted(cenas, key=int)
os.makedirs(OUT, exist_ok=True)
env = dict(os.environ, HF_HOME=r"D:\caches\hf", TRITON_CACHE_DIR=r"D:\caches\triton",
           TORCHINDUCTOR_CACHE_DIR=r"D:\caches\torchinductor", TEMP=r"D:\caches\temp", TMP=r"D:\caches\temp")
fila = []
for n in alvo:
    nome = f"cena{int(n):02d}_v"
    img = os.path.join(P, "img", nome + ".png")
    if os.path.exists(os.path.join(OUT, nome + ".mp4")) or not os.path.exists(img):
        continue
    c = cenas[str(n)]
    prompt = (c.get("anima") or f"{c['prompt']}. {MOVE}") + " " + ESTILO
    job = {"model_type": "ti2v_2_2_fastwan", "prompt": prompt, "negative_prompt": NEG, "image_prompt_type": "S",
           "image_start": img, "resolution": "704x1280", "video_length": 121, "seed": 42, "output_filename": nome}
    arq = os.path.join(AQUI, nome + ".json")
    json.dump(job, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fila.append((nome, arq))
print(f"[t3] {len(fila)} cenas na fila", flush=True)
if fila:
    with trava_gpu("novela T3 wan2.2", vram_mb=6500, ram_gb=12):
        for nome, arq in fila:
            t0 = time.time()
            print(f"[t3] {nome} iniciando", flush=True)
            r = subprocess.run([PY, "wgp.py", "--process", arq, "--output-dir", OUT, "--max-ram", "22"], cwd=WAN, env=env)
            print(f"[t3] {nome} código {r.returncode} em {(time.time()-t0)/60:.1f} min", flush=True)
print("[t3] FIM", flush=True)
