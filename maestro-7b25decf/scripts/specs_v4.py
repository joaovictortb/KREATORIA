# -*- coding: utf-8 -*-
"""Cria as specs v4 dos dois Reels, trocando as gravuras pelas cenas geradas no SDXL local."""
import json, os

SCR = os.path.join(os.environ["USERPROFILE"], "agentes", "os-xilas", "shared", "imagens", "scripts")
CENAS = os.path.join(os.environ["USERPROFILE"], "agentes", "os-xilas", "shared", "imagens", "sdxl", "cenas")

MAP = {
    "reel-rute-v4": ["rute_b0", "rute_b1", "rute_b2", "rute_b3"],
    "reel-efesios-v4": ["efesios_b0", "efesios_b1", "efesios_b2", "efesios_b3", "efesios_b4"],
}
BASE = {"reel-rute-v4": "reel-rute-v31", "reel-efesios-v4": "reel-efesios-v31"}

for slug, cenas in MAP.items():
    spec = json.load(open(os.path.join(SCR, "spec_%s.json" % BASE[slug]), encoding="utf-8"))
    spec["slug"] = slug
    images = [b for b in spec["blocks"] if b.get("kind") != "outro"]
    assert len(images) == len(cenas), (slug, len(images), len(cenas))
    for b, cid in zip(images, cenas):
        b["img"] = os.path.join(CENAS, cid + ".png")
        b["credit"] = ""  # sem credito: imagem gerada por IA
    out = os.path.join(SCR, "spec_%s.json" % slug)
    json.dump(spec, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("ok", out, len(images), "cenas")
