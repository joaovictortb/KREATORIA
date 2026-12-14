"""Elenco de vozes para a novela (TIPO B): uma voz clonada fixa por papel.

    python -m estudio.elenco extrair     # melhor fala de cada locutor do MLS português -> vozes/elenco/refs/
    python -m estudio.elenco amostras    # mesma frase em todas as vozes (Voice Studio) -> vozes/elenco/elenco_amostras.mp3
    python -m estudio.elenco papel mulher_jovem mls_12345   # grava vozes/voz_elenco_mulher_jovem.json

Fonte: Multilingual LibriSpeech português (partições test + dev, baixadas em D:/caches/mls_pt), licença CC BY 4.0:
crédito na descrição ("Vozes: Multilingual LibriSpeech, CC BY 4.0"). Locutores de audiolivro de domínio público,
nunca dublador nem pessoa famosa. Cada referência começa e termina em silêncio e tem só o texto do .txt (lição 10/12).
"""
import glob, io, json, os, subprocess, sys

import numpy as np

from . import narracao
from .gpu import trava_gpu

VOZES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vozes")
ELENCO = os.path.join(VOZES, "elenco")
REFS = os.path.join(ELENCO, "refs")
MLS = r"D:\caches\mls_pt"
FRASE = "Minha filha, o caminho foi longo. Mas a promessa de Deus nunca falhou, e amanhã voltaremos para casa."
DUR_MIN, DUR_MAX = 11.0, 17.0


def _wav(dados_audio, destino):
    """Bytes do parquet (flac/opus 16 kHz) -> wav 24 kHz mono, sem silêncio sobrando, com fade e 0,25 s de silêncio nas pontas."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "-", "-af",
                    "silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,"
                    "areverse,afade=t=in:d=0.08,areverse,afade=t=in:d=0.12,areverse,adelay=250:all=1,apad=pad_dur=0.25",
                    "-ac", "1", "-ar", "24000", destino], input=dados_audio, check=True)


def _limpeza(caminho):
    """Nota de limpeza: diferença (dB) entre trechos com voz e o chão de ruído. Maior = gravação mais limpa."""
    y = narracao.alinhar.audio_16k(caminho)
    q = y[: len(y) // 400 * 400].reshape(-1, 400)
    rms = 20 * np.log10(np.sqrt((q ** 2).mean(1)) + 1e-9)
    return float(np.percentile(rms, 90) - np.percentile(rms, 10))


def extrair():
    import pyarrow.parquet as pq
    os.makedirs(REFS, exist_ok=True)
    fichas = {}
    for part in ("test", "dev"):
        t = pq.read_table(os.path.join(MLS, f"{part}.parquet")).to_pylist()
        por_locutor = {}
        for r in t:
            if DUR_MIN <= r["audio_duration"] <= DUR_MAX:
                por_locutor.setdefault(r["speaker_id"], []).append(r)
        for spk, falas in por_locutor.items():
            melhor = None
            for r in sorted(falas, key=lambda r: -r["audio_duration"])[:8]:   # as 8 mais longas: escolhe a mais limpa
                tmp = os.path.join(REFS, "_tmp.wav"); _wav(r["audio"]["bytes"], tmp)
                nota = _limpeza(tmp)
                if not melhor or nota > melhor[0]:
                    melhor = (nota, r)
            nota, r = melhor
            nome = f"mls_{spk}"
            _wav(r["audio"]["bytes"], os.path.join(REFS, nome + ".wav"))
            open(os.path.join(REFS, nome + ".txt"), "w", encoding="utf-8").write(r["transcript"].strip())
            f0 = narracao.f0_mediano(os.path.join(REFS, nome + ".wav"))
            fichas[nome] = {"f0": round(f0), "sexo": "F" if f0 > 155 else "M", "limpeza_db": round(nota, 1),
                            "dur": round(r["audio_duration"], 1), "id": r["id"], "particao": part}
            print(f"{nome}: {fichas[nome]}", flush=True)
    if os.path.exists(os.path.join(REFS, "_tmp.wav")):
        os.remove(os.path.join(REFS, "_tmp.wav"))
    json.dump(fichas, open(os.path.join(ELENCO, "fichas.json"), "w", encoding="utf-8"), indent=1)


def amostras():
    fichas = json.load(open(os.path.join(ELENCO, "fichas.json"), encoding="utf-8"))
    pasta = os.path.join(ELENCO, "amostras"); os.makedirs(pasta, exist_ok=True)
    ordem = sorted(fichas, key=lambda k: (fichas[k]["sexo"], -fichas[k]["f0"]))   # mulheres (agudo->grave), depois homens
    from .servidor_voz import voz_ligada
    with trava_gpu("elenco de vozes", vram_mb=3000, ram_gb=4, liberar_voz=False), voz_ligada():
        for i, nome in enumerate(ordem, 1):
            destino = os.path.join(pasta, f"{i:02d}_{nome}.wav")
            fichas[nome]["n"] = i
            if os.path.exists(destino):
                continue
            cfg = {"engine": "voxcpm2", "seed": 7, "ref_audio": f"elenco/refs/{nome}.wav", "ref_text_arquivo": f"elenco/refs/{nome}.txt"}
            arq_cfg = os.path.join(VOZES, "_teste_elenco.json"); json.dump(cfg, open(arq_cfg, "w", encoding="utf-8"))
            nar = narracao.Narrador("_teste_elenco.json")
            fichas[nome]["whisper"] = round(nar.gerar(FRASE, destino, f"voz {i} {nome}"), 2)
        os.remove(os.path.join(VOZES, "_teste_elenco.json"))
    json.dump(fichas, open(os.path.join(ELENCO, "fichas.json"), "w", encoding="utf-8"), indent=1)
    # um áudio só para ouvir: "bip" + número falado não precisa; bip curto entre vozes e lista numerada ao lado
    arqs = sorted(glob.glob(os.path.join(pasta, "*.wav")))
    lista = os.path.join(pasta, "_lista.txt")
    bip = os.path.join(pasta, "_bip.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=880:d=0.15", "-af", "apad=pad_dur=0.6",
                    "-ar", "44100", "-ac", "1", bip], check=True)
    open(lista, "w", encoding="utf-8").write("".join(f"file '{a}'\nfile '{bip}'\n" for a in arqs).replace("\\", "/"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista, "-ar", "44100", "-b:a", "160k",
                    os.path.join(ELENCO, "elenco_amostras.mp3")], check=True)
    with open(os.path.join(ELENCO, "LEIA.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"Frase: {FRASE}\nOrdem no elenco_amostras.mp3 (bip entre vozes):\n")
        for nome in ordem:
            f = fichas[nome]
            fh.write(f"{f['n']:2d}. {nome}  {'mulher' if f['sexo'] == 'F' else 'homem'}, tom {f['f0']} Hz, "
                     f"limpeza {f['limpeza_db']} dB, Whisper {f.get('whisper', '?')}\n")
    print("ouvir:", os.path.join(ELENCO, "elenco_amostras.mp3"), flush=True)


def papel(nome_papel, locutor, speed=0.95):
    cfg = {"_nota": f"Elenco da novela: papel {nome_papel}. Clone MLS português ({locutor}), CC BY 4.0.",
           "engine": "voxcpm2", "seed": 7, "speed": speed,
           "ref_audio": f"elenco/refs/{locutor}.wav", "ref_text_arquivo": f"elenco/refs/{locutor}.txt"}
    destino = os.path.join(VOZES, f"voz_elenco_{nome_papel}.json")
    json.dump(cfg, open(destino, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("papel gravado:", destino, flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "extrair":
        extrair()
    elif cmd == "amostras":
        amostras()
    elif cmd == "papel" and len(sys.argv) == 4:
        papel(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
