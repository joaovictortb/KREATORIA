# -*- coding: utf-8 -*-
"""open_clip: similaridade imagem x descrição da cena. Escolhe a melhor variação e grava pN/escolha.json e pN/scores.csv.
Uso: python score.py N"""
import os, sys, json, csv
sys.path.insert(0, "C:/Users/João/agentes/os-xilas/shared/pylibs")
import torch, open_clip
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from parse_parte import parse
N = int(sys.argv[1]); P = os.path.join(HERE, f"p{N}")
model, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
tok = open_clip.get_tokenizer("ViT-B-32"); model.eval()
rows, escolha = [], {}
with torch.no_grad():
    for c in parse(N):
        txt = tok([c["desc"][:300]])
        tf = model.encode_text(txt); tf /= tf.norm(dim=-1, keepdim=True)
        best = None
        for var in (1, 2):
            sc = []
            for f in ("v", "h"):
                p = os.path.join(P, "img", f"cena{c['n']:02d}_v{var}_{f}.png")
                im = pre(Image.open(p).convert("RGB")).unsqueeze(0)
                imf = model.encode_image(im); imf /= imf.norm(dim=-1, keepdim=True)
                sc.append(float((imf @ tf.T).item()))
            s = sum(sc) / 2
            rows.append({"cena": c["n"], "variacao": var, "sim_vertical": round(sc[0], 4), "sim_horizontal": round(sc[1], 4), "media": round(s, 4)})
            if best is None or s > best[1]:
                best = (var, s)
        escolha[f"{c['n']:02d}"] = best[0]
json.dump(escolha, open(os.path.join(P, "escolha.json"), "w"), indent=1)
with open(os.path.join(P, "scores.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(escolha)
