# -*- coding: utf-8 -*-
"""Renderiza os projetos reel-*-v5 (HyperFrames) e mistura o pad ambiente no final."""
import os, sys, glob, subprocess

VIDEO = r"C:\Users\João\agentes\os-xilas\shared\video"
DEST = r"C:\Users\João\agentes\os-xilas\maestro-7b25decf\reels"
MIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mix_pad_ambiente.py")

for slug in (sys.argv[1:] or ["reel-rute-v5", "reel-efesios-v5"]):
    proj = os.path.join(VIDEO, slug)
    print("===== RENDER", slug, flush=True)
    before = set(glob.glob(os.path.join(proj, "renders", "*.mp4")))
    r = subprocess.run("npx --yes hyperframes@0.10.10 render", cwd=proj, shell=True)
    if r.returncode != 0:
        print("RENDER_FAIL", slug, r.returncode, flush=True); sys.exit(1)
    after = sorted(set(glob.glob(os.path.join(proj, "renders", "*.mp4"))) - before,
                   key=os.path.getmtime, reverse=True)
    if not after:
        after = sorted(glob.glob(os.path.join(proj, "renders", "*.mp4")), key=os.path.getmtime, reverse=True)
    src = after[0]
    print("RENDER_OK", src, os.path.getsize(src), flush=True)
    out = os.path.join(DEST, slug + "-pad.mp4")
    m = subprocess.run([sys.executable, "-u", MIX, src, out])
    if m.returncode != 0:
        print("MIX_FAIL", slug, flush=True); sys.exit(1)
    print("PAD_OK", out, os.path.getsize(out), flush=True)

print("ALL_OK", flush=True)
