# -*- coding: utf-8 -*-
"""Capas HD (render nativo 4x + LANCZOS) reaproveitando o kit de gerar_pecas_facebook.py.
grupo 1640x856 | pagina 1640x924 (conteudo na faixa central 1640x624 = recorte desktop)."""
import os, sys
from PIL import Image, ImageDraw
SRC = r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts\gerar_pecas_facebook.py"
txt = open(SRC, encoding="utf-8").read()
kit = txt.split("# ---------------- PERFIL")[0]
g = {}; exec(kit, g)
OUT = sys.argv[1]
SS = g["SS"]

def cover(Wc, Hc, Hcontent, yc=None):
    Wp, Hp, Hq = Wc*SS, Hc*SS, Hcontent*SS
    F_, fit, fit_tracked, tracked, ink, emblem = g["F"], g["fit"], g["fit_tracked"], g["tracked"], g["ink"], g["emblem"]
    q1, q2 = "Eu e a minha casa", "serviremos ao Senhor."
    REF = "Josu\u00e9 24:15  \u00b7  Almeida Revista e Corrigida"
    fq1 = fit("PlayfairDisplay-var.ttf", "SemiBold", q1, Wp*0.56, Hq*0.13)
    fq2 = fit("PlayfairDisplay-Italic-var.ttf", "Medium Italic", q2, Wp*0.60, Hq*0.13)
    fr, ftr = fit_tracked("Nunito-var.ttf", "SemiBold", REF, Wp*0.50, Hq*0.052, 0.05)
    s = Hq*0.295
    dp = ImageDraw.Draw(Image.new("RGB",(10,10)))
    b1=dp.textbbox((0,0),q1,font=fq1); b2=dp.textbbox((0,0),q2,font=fq2); b3=dp.textbbox((0,0),REF,font=fr)
    h1,h2=b1[3]-b1[1],b2[3]-b2[1]; h3=b3[3]-b3[1]
    g1,gl,g2,g3=Hq*0.038,fq1.size*0.20,Hq*0.030,Hq*0.028; hr=Hq*0.012; he=s*1.20
    total=he+g1+h1+gl+h2+g2+hr+g3+h3
    y=(Hp-total)/2 if yc is None else yc*SS-total/2
    im=g["base_canvas"](Wp,Hp,glow=(0.5,0.40),glow_r=0.9); d=ImageDraw.Draw(im)
    d.line([(Wp*0.012,Hp*0.5),(Wp*0.20,Hp*0.5)],fill=(224,206,180),width=max(2,int(Hq*.006)))
    d.line([(Wp*0.80,Hp*0.5),(Wp*0.988,Hp*0.5)],fill=(224,206,180),width=max(2,int(Hq*.006)))
    emblem(im,Wp/2,y,s,rays=True); y+=he+g1
    ink(d,q1,fq1,Wp/2,y,g["ESPRESSO"]); y+=h1+gl
    ink(d,q2,fq2,Wp/2,y,g["TERRA"]); y+=h2+g2
    d.line([(Wp/2-Wp*0.038,y+hr/2),(Wp/2+Wp*0.038,y+hr/2)],fill=g["GOLD"],width=max(2,int(Hq*.007))); y+=hr+g3
    tracked(d,Wp/2,y-b3[1],REF,fr,g["GOLD_D"],ftr)
    print("%dx%d massa %.0f/%d px (conteudo em %d)"%(Wc,Hc,total/SS,Hc,Hcontent))
    return im.resize((Wc,Hc),Image.LANCZOS).convert("RGB")

os.makedirs(OUT, exist_ok=True)
cover(1640,856,540).save(os.path.join(OUT,"grupo-capa-1640x856.png"),optimize=True)
cover(1640,924,470,yc=425).save(os.path.join(OUT,"pagina-capa-1640x924.png"),optimize=True)
