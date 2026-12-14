"""Amostra de um narrador (página Narradores do painel).

    python -m estudio.amostra_voz narradores/narr_avo.json D:/saida/amostra.wav [--congelar]

Gera uma frase fixa com a voz do JSON (mesmos campos de vozes/*.json). Com --congelar, a amostra vira a
referência de clone da voz (ref_audio + ref_text_arquivo): o timbre desenhado pelo prompt fica igual em todas as
falas, como foi feito com o senhor D1 (10/12). Sem --congelar, só grava a amostra.
"""
import argparse, json, os, shutil

from .gpu import trava_gpu
from .narracao import Narrador, para_falar
from .serie import VOZES
from .servidor_voz import voz_ligada

FRASE = ("Naquele tempo, uma jovem chamada Ester vivia longe da sua terra. "
         "Ela não sabia, mas Deus já preparava um caminho para salvar todo o seu povo.")


def congelar(arq_voz, amostra):
    """Copia a amostra para junto do JSON e passa a clonar dela (mantém instruct, seed e speed)."""
    caminho = os.path.join(VOZES, arq_voz)
    cfg = json.load(open(caminho, encoding="utf-8"))
    base = os.path.splitext(arq_voz)[0]
    ref_wav, ref_txt = f"{base}_ref.wav", f"{base}_ref.txt"
    shutil.copyfile(amostra, os.path.join(VOZES, ref_wav))
    with open(os.path.join(VOZES, ref_txt), "w", encoding="utf-8") as fh:
        fh.write(FRASE)
    cfg.update({"ref_audio": ref_wav, "ref_text_arquivo": ref_txt})
    with open(caminho, "w", encoding="utf-8") as fh:
        json.dump(cfg, fh, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voz"); ap.add_argument("saida"); ap.add_argument("--congelar", action="store_true")
    a = ap.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(a.saida)), exist_ok=True)
    nar = Narrador(a.voz)
    with trava_gpu(f"amostra {a.voz}", vram_mb=3000, ram_gb=4.0, liberar_voz=False), voz_ligada():
        nar.gerar(para_falar(FRASE), a.saida, "amostra")
    if a.congelar and not nar.ref:
        congelar(a.voz, a.saida)
        print("[amostra] voz congelada como referência de clone", flush=True)
    print(f"[amostra] pronta: {a.saida}", flush=True)


if __name__ == "__main__":
    main()
