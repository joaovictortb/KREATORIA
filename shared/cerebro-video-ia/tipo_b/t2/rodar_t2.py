"""T2 do Tipo B: anima 3 cenas aprovadas do Jonas p3 com Wan 2.2 5B (Wan2GP), respeitando a trava da GPU.
Uso: python rodar_t2.py [nome_job ...]   (sem argumentos roda todos os .json da pasta, rápidos primeiro)"""
import glob, os, subprocess, sys, time
sys.path.insert(0, r"D:\agentes\os-xilas\studio-1445b283\reencontro")
from estudio.gpu import trava_gpu

AQUI = os.path.dirname(os.path.abspath(__file__))
WAN = r"D:\Programas\Wan2GP"
PY = os.path.join(WAN, ".venv", "Scripts", "python.exe")
OUT = os.path.join(AQUI, "out")

jobs = sys.argv[1:] or sorted((os.path.basename(p)[:-5] for p in glob.glob(os.path.join(AQUI, "*.json"))),
                              key=lambda n: (not n.startswith("ti2v_2_2_fastwan"), n))
os.makedirs(OUT, exist_ok=True)
env = dict(os.environ, HF_HOME=r"D:\caches\hf", TRITON_CACHE_DIR=r"D:\caches\triton",
           TORCHINDUCTOR_CACHE_DIR=r"D:\caches\torchinductor", TEMP=r"D:\caches\temp", TMP=r"D:\caches\temp")
with trava_gpu("tipo B T2 wan2.2", vram_mb=6500, ram_gb=12):
    for n in jobs:
        t0 = time.time()
        print(f"[t2] {n} iniciando", flush=True)
        r = subprocess.run([PY, "wgp.py", "--process", os.path.join(AQUI, n + ".json"),
                            "--output-dir", OUT, "--max-ram", "22"], cwd=WAN, env=env)
        print(f"[t2] {n} saiu código {r.returncode} em {(time.time()-t0)/60:.1f} min", flush=True)
