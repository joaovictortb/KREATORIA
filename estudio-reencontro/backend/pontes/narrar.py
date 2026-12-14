"""Roda com o Python do pipeline: narra blocos com a mesma receita de `estudio.narracao`.

Uso: python narrar.py <pedido.json>
pedido: {"voz", "velocidade", "pausa_frase", "pausa_virgula", "itens": [{"indice", "texto", "semente", "saida"}]}
Uma linha por bloco pronto: PRONTO {"indice", "nota", "palavras"}. A trava da placa é pega aqui.
"""

import json
import sys

import requests
from estudio import alinhar, narracao
from estudio.gpu import trava_gpu
from estudio.servidor_voz import voz_ligada

with open(sys.argv[1], encoding="utf-8") as fh:
    pedido = json.load(fh)
narrador = narracao.Narrador(pedido["voz"])
if pedido.get("velocidade"):
    narrador.cfg["speed"] = pedido["velocidade"]
semente_padrao = narrador.cfg.get("seed", 7)

with trava_gpu("narração (painel)", vram_mb=3000, ram_gb=4.0, liberar_voz=False), voz_ligada():
    try:
        for item in pedido["itens"]:
            narrador.cfg["seed"] = item["semente"] or semente_padrao
            nota = narrador.gerar(narracao.para_falar(item["texto"]), item["saida"], f"bloco {item['indice']}")
            palavras = alinhar.alinhar(item["saida"], item["texto"])
            palavras = narracao.respirar(item["saida"], palavras, pedido["pausa_frase"], pedido["pausa_virgula"])
            pronto = {"indice": item["indice"], "nota": round(nota, 2), "palavras": palavras}
            print("PRONTO " + json.dumps(pronto, ensure_ascii=False), flush=True)
    finally:
        requests.post(f"{narracao.API}/model/unload/engine:{narrador.cfg['engine']}", timeout=60)
