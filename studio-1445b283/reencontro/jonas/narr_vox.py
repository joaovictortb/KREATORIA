# -*- coding: utf-8 -*-
"""Narração local com o Voice Studio (VoxCPM2, voz escolhida em ../vozes/voz_escolhida.json).
Gera pN/voz/cenaXX.wav e pN/voz/cartao.wav (44,1 kHz mono) e pN/tempos.json com o tempo REAL de cada
palavra (faster-whisper via alinhar.py). Confere cada cena: se o que foi ouvido não bater com o roteiro,
tenta de novo com outra seed.
Uso: python narr_vox.py N [cenas]     ex.: python narr_vox.py 3   |   python narr_vox.py 3 4,7"""
import difflib, json, os, re, subprocess, sys, time
import requests

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from parse_parte import parse
import alinhar

N = int(sys.argv[1])
SO = {int(x) for x in sys.argv[2].split(",")} if len(sys.argv) > 2 else None
VOZES = os.path.join(AQUI, "..", "vozes")
CFG = json.load(open(os.path.join(VOZES, "voz_escolhida.json"), encoding="utf-8"))
REF = os.path.join(VOZES, CFG["ref_audio"])
REF_TXT = open(os.path.join(VOZES, CFG["ref_text_arquivo"]), encoding="utf-8").read().strip()
API = "http://127.0.0.1:3900"
PASTA = os.path.join(AQUI, f"p{N}"); VOZ = os.path.join(PASTA, "voz"); os.makedirs(VOZ, exist_ok=True)


def para_falar(frase):
    """Texto enviado ao TTS: sem aspas; SENHOR em caixa alta vira Senhor (senão pode soletrar)."""
    t = re.sub(r"[\"“”']", "", frase)
    return t.replace("SENHOR", "Senhor").replace("Veja na parte", "Veja na parte").strip()


def sintetizar(texto, destino, seed):
    with open(REF, "rb") as fh:
        r = requests.post(f"{API}/generate", timeout=900,
                          files={"ref_audio": ("ref.wav", fh, "audio/wav")},
                          data={"text": texto, "language": "pt", "engine": CFG["engine"], "ref_text": REF_TXT,
                                "seed": str(seed), "trim_engine_silence": "true"})
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("audio"):
        raise RuntimeError(f"Voice Studio respondeu {r.status_code}: {r.text[:200]}")
    bruto = destino + ".bruto.wav"
    open(bruto, "wb").write(r.content)
    # 44,1 kHz mono, sem silêncio sobrando no começo e no fim (o build junta as cenas com pausa fixa)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", bruto, "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,apad=pad_dur=0.05",
                    "-ac", "1", "-ar", "44100", destino], check=True)
    os.remove(bruto)


def norm(t):
    return [alinhar._norm(w) for w in t.split() if alinhar._norm(w)]


def conferir(caminho, texto):
    ouvido = " ".join(w for w, _, _ in alinhar.ouvir(caminho))
    return difflib.SequenceMatcher(None, norm(texto), norm(ouvido)).ratio(), ouvido


def gerar(texto, destino, rotulo):
    melhor = None
    for tentativa, seed in enumerate([CFG["seed"], 11, 23]):
        t0 = time.time()
        sintetizar(texto, destino, seed)
        nota, ouvido = conferir(destino, texto)
        print(f"{rotulo}: tentativa {tentativa + 1}, confere {nota:.0%} ({round(time.time() - t0)} s)", flush=True)
        if melhor is None or nota > melhor[0]:
            melhor = (nota, seed)
        if nota >= 0.9:
            return nota
    if melhor[1] != seed:  # a última não foi a melhor: refaz com a melhor seed
        sintetizar(texto, destino, melhor[1])
    print(f"AVISO {rotulo}: melhor conferência {melhor[0]:.0%}, revisar ouvindo", flush=True)
    return melhor[0]


cenas = parse(N)
arq_tempos = os.path.join(PASTA, "tempos.json")
tempos = {t["n"]: t for t in json.load(open(arq_tempos, encoding="utf-8"))} if os.path.exists(arq_tempos) and SO else {}
alvo = [c for c in cenas if SO is None or c["n"] in SO]
for i, c in enumerate(alvo, 1):
    destino = os.path.join(VOZ, f"cena{c['n']:02d}.wav")
    gerar(para_falar(c["frase"]), destino, f"cena {i} de {len(alvo)}")
    tempos[c["n"]] = {"n": c["n"], "frase": c["frase"], "palavras": alinhar.alinhar(destino, c["frase"])}
json.dump([tempos[k] for k in sorted(tempos)], open(arq_tempos, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if SO is None:
    cartao = (f"Continua na parte {N + 1}. Manda para quem precisa ouvir isso hoje. Comente amém." if N < 5 else
              "Esta foi a última parte. Manda para quem precisa ouvir isso hoje. Comente amém.")
    gerar(cartao, os.path.join(VOZ, "cartao.wav"), "cartão final")

requests.post(f"{API}/model/unload/engine:{CFG['engine']}", timeout=60)  # devolve a memória da placa de vídeo
print("ok", flush=True)
