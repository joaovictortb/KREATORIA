# -*- coding: utf-8 -*-
"""Lê a tabela cena a cena de shared/jonas-serie/parteN.md.
Uso: python parse_parte.py N  -> imprime JSON: [{n, frase, ref, desc}]"""
import sys, json, re
SER = "C:/Users/João/agentes/os-xilas/shared/jonas-serie"
def parse(n):
    cenas = []
    for line in open(f"{SER}/parte{n}.md", encoding="utf-8"):
        if not line.startswith("|") or re.match(r"^\|\s*-", line) or "nº" in line:
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 5 and c[0].isdigit():
            cenas.append({"n": int(c[0]), "frase": c[1], "ref": c[2], "desc": c[3], "pers": c[4]})
    return cenas
if __name__ == "__main__":
    print(json.dumps(parse(int(sys.argv[1])), ensure_ascii=False, indent=1))
