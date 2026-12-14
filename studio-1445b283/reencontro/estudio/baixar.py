"""Baixa um arquivo grande em pedaços paralelos (HTTP Range) e confere o SHA-256.

Uso: python -m estudio.baixar URL DESTINO SHA256 [conexoes]
Um fluxo só do Hugging Face sai a ~0,5 MB/s; com 16 pedaços em paralelo usa a banda toda.
Retomável: cada pedaço pronto fica registrado em DESTINO.partes.json.
"""
import hashlib, json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

import requests

PEDACO = 16 * 1024 * 1024


def baixar(url, destino, sha256, conexoes=16):
    r = requests.head(url, allow_redirects=True, timeout=30)
    r.raise_for_status()
    url_final, total = r.url, int(r.headers["Content-Length"])
    parcial, arq_partes = destino + ".parcial", destino + ".partes.json"
    feitas = set(json.load(open(arq_partes))) if os.path.exists(arq_partes) else set()
    if not os.path.exists(parcial):
        with open(parcial, "wb") as f:
            f.truncate(total)
    pedacos = [(i, i * PEDACO, min(total, (i + 1) * PEDACO) - 1) for i in range((total + PEDACO - 1) // PEDACO)]
    trava, baixado, t0 = threading.Lock(), [0], time.time()

    def um(p):
        i, ini, fim = p
        if i in feitas:
            return
        for tentativa in range(5):
            try:
                resp = requests.get(url_final, headers={"Range": f"bytes={ini}-{fim}"}, stream=True, timeout=60)
                resp.raise_for_status()
                dados = resp.content
                if len(dados) != fim - ini + 1:
                    raise IOError("pedaço incompleto")
                with trava:
                    with open(parcial, "r+b") as f:
                        f.seek(ini); f.write(dados)
                    feitas.add(i); baixado[0] += len(dados)
                    json.dump(sorted(feitas), open(arq_partes, "w"))
                return
            except (requests.RequestException, IOError):
                time.sleep(2 * (tentativa + 1))
        raise RuntimeError(f"pedaço {i} falhou 5 vezes")

    def progresso():
        while len(feitas) < len(pedacos):
            time.sleep(10)
            v = baixado[0] / max(1, time.time() - t0) / 1e6
            print(f"{len(feitas)}/{len(pedacos)} pedaços, {v:.1f} MB/s", flush=True)

    threading.Thread(target=progresso, daemon=True).start()
    with ThreadPoolExecutor(conexoes) as ex:
        list(ex.map(um, pedacos))
    h = hashlib.sha256()
    with open(parcial, "rb") as f:
        for bloco in iter(lambda: f.read(16 * 1024 * 1024), b""):
            h.update(bloco)
    if h.hexdigest() != sha256:
        raise RuntimeError(f"SHA-256 não confere: {h.hexdigest()}")
    os.replace(parcial, destino); os.remove(arq_partes)
    print(f"pronto e conferido: {destino} ({total / 1e9:.2f} GB em {round(time.time() - t0)} s)", flush=True)


if __name__ == "__main__":
    baixar(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 16)
