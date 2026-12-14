# -*- coding: utf-8 -*-
"""Kit visual Reencontro em Familia - identidade registrada em shared/imagens/guia-visual.md
Paleta creme #F7EEE1 / espresso #33241D / terracota #B4553A / ouro #C9A063 / ouro escuro #8A6630
Fontes: Playfair Display (var) + Nunito (var). Sem rostos, sem pessoas.
"""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE  = os.path.join(os.path.expanduser('~'), 'agentes', 'os-xilas', 'shared', 'imagens')
FONTS = os.path.join(BASE, 'fontes')
OUT   = os.path.join(BASE, 'semana1')
os.makedirs(OUT, exist_ok=True)

CREAM=(247,238,225); CREAM_D=(236,220,198); ESPRESSO=(51,36,29)
TERRA=(180,85,58); GOLD=(201,160,99); GOLD_D=(138,102,48)
HANDLE='@reencontroemfamilia'

def F(name, weight, size):
    f = ImageFont.truetype(os.path.join(FONTS,name), int(size))
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f

def fit(name, weight, text, maxw, start, minsize=10):
    size=int(start)
    while size>minsize:
        f=F(name,weight,size)
        if f.getlength(text)<=maxw: return f
        size-=1
    return F(name,weight,minsize)

def wrap(f, text, maxw):
    words=text.split(); lines=[]; cur=''
    for w in words:
        t=(cur+' '+w).strip()
        if f.getlength(t)<=maxw or not cur: cur=t
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines

def fit_wrap(name, weight, text, maxw, start, maxlines, minsize=12):
    size=int(start)
    while size>minsize:
        f=F(name,weight,size); ls=wrap(f,text,maxw)
        if len(ls)<=maxlines: return f,ls
        size-=1
    f=F(name,weight,minsize); return f, wrap(f,text,maxw)

def tracked_w(f, tr, text):
    return f.getlength(text)+tr*(len(text)-1)

def draw_tracked(d, cx, y_top, text, f, fill, tr):
    b=d.textbbox((0,0),text,font=f)
    w=tracked_w(f,tr,text); x=cx-w/2
    for ch in text:
        cb=d.textbbox((0,0),ch,font=f)
        d.text((x-cb[0], y_top-b[1]), ch, font=f, fill=fill)
        x+=f.getlength(ch)+tr
    return b[3]-b[1]

def draw_ink(d, cx, y_top, text, f, fill):
    b=d.textbbox((0,0),text,font=f)
    d.text((cx-(b[2]-b[0])/2-b[0], y_top-b[1]), text, font=f, fill=fill)
    return b[3]-b[1]

def draw_lines(d, cx, y_top, lines, f, fill, lh):
    h=0
    for i,l in enumerate(lines):
        h=draw_ink(d,cx,y_top+i*lh,l,f,fill)
    return (len(lines)-1)*lh+h

def base_canvas(W, H, glow=(0.5,0.42), glow_r=0.9, glow_amt=0.55, seed=7):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = np.minimum(xx, W-1-xx)/(W*0.5); dy = np.minimum(yy, H-1-yy)/(H*0.5)
    v = np.clip(np.minimum(dx,dy)/0.55, 0, 1)**1.3
    c0=np.array(CREAM_D,dtype=np.float32); c1=np.array(CREAM,dtype=np.float32)
    bg = c0[None,None,:]+(c1-c0)[None,None,:]*v[:,:,None]
    gd = np.sqrt((xx/W-glow[0])**2+(yy/H-glow[1])**2)/glow_r
    g  = np.clip(1-gd,0,1)**2*glow_amt
    bg = bg+(np.array([255,250,238],dtype=np.float32)-bg)*g[:,:,None]
    rng=np.random.default_rng(seed)
    bg = bg+rng.normal(0,1.5,(H,W,1))
    return Image.fromarray(np.clip(bg,0,255).astype(np.uint8),'RGB')

# ---------------- MARCA: anel + anel fino + cruz + raios ----------------
def emblem(im, cx, top, s, rays=True, ring=TERRA):
    d=ImageDraw.Draw(im)
    r=s/2.0; lw=max(3,int(s*0.030))
    d.ellipse([cx-r,top,cx+r,top+s], outline=ring, width=lw)
    r2=r*0.925
    d.ellipse([cx-r2,top+r-r2,cx+r2,top+r+r2], outline=GOLD, width=max(2,int(s*0.009)))
    cw=s*0.052; vt,vb=top+s*0.205, top+s*0.795
    d.rectangle([cx-cw/2,vt,cx+cw/2,vb], fill=ESPRESSO)
    hw=s*0.300; hy=top+s*0.355
    d.rectangle([cx-hw/2,hy-cw/2,cx+hw/2,hy+cw/2], fill=ESPRESSO)
    if rays:
        R0,R1=r*1.06,r*1.22
        for ang in (-46,-23,0,23,46):
            a=math.radians(ang)
            d.line([(cx+math.sin(a)*R0, top+r-math.cos(a)*R0),
                    (cx+math.sin(a)*R1, top+r-math.cos(a)*R1)], fill=GOLD, width=max(2,int(s*0.013)))
    return s*(1.22 if rays else 1.0)

def celestial_rays(im, cx, cy, r_in, r_out, n=9):
    ov=Image.new('RGBA', im.size, (0,0,0,0)); d=ImageDraw.Draw(ov)
    for i in range(n):
        a=math.radians(-90 + (i-(n-1)/2)*16)
        d.polygon([(cx+math.cos(a-0.045)*r_in, cy+math.sin(a-0.045)*r_in),
                   (cx+math.cos(a+0.045)*r_in, cy+math.sin(a+0.045)*r_in),
                   (cx+math.cos(a)*r_out, cy+math.sin(a)*r_out)], fill=(201,160,99,26))
    im.paste(Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'), (0,0))

def hairline_frame(im, inset_frac=0.052, alpha=58):
    W,H=im.size; d=ImageDraw.Draw(im, 'RGBA')
    i=int(min(W,H)*inset_frac); th=max(2,int(min(W,H)*0.0018))
    d.rectangle([i,i,W-1-i,H-1-i], outline=(201,160,99,alpha), width=th)
    j=i+int(min(W,H)*0.012)
    d.rectangle([j,j,W-1-j,H-1-j], outline=(201,160,99,alpha//2), width=max(1,th-1))

def finish(im, name, size):
    p=os.path.join(OUT,name)
    im.resize(size, Image.LANCZOS).convert('RGB').save(p,'PNG',optimize=True)
    return p

# ---------------- pilha vertical de blocos centralizada ----------------
def stack(im, items, band=(0.0,1.0), ss=2):
    """items: (kind, ...) - ver comentario em cada kind. Desenha centralizado na faixa."""
    W,H=im.size; d=ImageDraw.Draw(im)
    maxw=W*0.80
    ops=[]
    for it in items:
        k=it[0]
        if k=='emblem':
            s=it[1]*W
            ry = it[2] if len(it)>2 else True
            ops.append(('emblem',s,s*(1.22 if ry else 1.0)))
        elif k=='kicker':
            text=it[1].upper(); size=it[2]*ss
            f=fit('Nunito-var.ttf','Bold',text,maxw,size); tr=f.size*0.16
            ops.append(('kicker',text,f,tr,f.size*1.5))
        elif k=='title':
            text=it[1]; color=it[2] if len(it)>2 else ESPRESSO; size=it[3] if len(it)>3 else 96*ss
            ml=it[4] if len(it)>4 else 4
            f,ls=fit_wrap('PlayfairDisplay-var.ttf','Bold',text,maxw,size,ml,48*ss)
            ops.append(('lines',ls,f,color,lh_f:=f.size*1.16,len(ls)*lh_f))
        elif k=='italic':
            text=it[1]; color=it[2] if len(it)>2 else TERRA; size=it[3] if len(it)>3 else 76*ss
            f,ls=fit_wrap('PlayfairDisplay-Italic-var.ttf','Medium Italic',text,maxw,size,it[4] if len(it)>4 else 3,40*ss)
            ops.append(('lines',ls,f,color,f.size*1.18,len(ls)*f.size*1.18))
        elif k=='verse':
            text=it[1]; size=it[2]*ss; ml=it[3] if len(it)>3 else 6
            f,ls=fit_wrap('PlayfairDisplay-var.ttf','Bold',text,maxw,size,ml,48*ss)
            ops.append(('lines',ls,f,ESPRESSO,f.size*1.20,len(ls)*f.size*1.20))
        elif k=='body':
            text=it[1]; size=it[2]*ss; color=it[3] if len(it)>3 else ESPRESSO; ml=it[4] if len(it)>4 else 8
            f,ls=fit_wrap('Nunito-var.ttf','SemiBold',text,maxw,size,ml,30*ss)
            ops.append(('lines',ls,f,color,f.size*1.42,len(ls)*f.size*1.42))
        elif k=='ref':
            text=it[1].upper(); size=it[2]*ss
            f=fit('Nunito-var.ttf','Bold',text,maxw,size); tr=f.size*0.14
            ops.append(('kicker',text,f,tr,f.size*1.5))
        elif k=='rule':
            w=it[1]*W; ops.append(('rule',w,max(2,int(W*0.0022))))
        elif k=='gap':
            ops.append(('gap',it[1]*H))
        elif k=='ray-gap':
            ops.append(('gap',it[1]*H))
    total=sum(o[-1] for o in ops)
    top=band[0]*H+((band[1]-band[0])*H-total)/2.0
    y=top
    for o in ops:
        k=o[0]
        if k=='emblem':
            emblem(im, W/2, y, o[1], rays=True)
        elif k=='kicker':
            draw_tracked(d,W/2,y,o[1],o[2],GOLD_D,o[3])
        elif k=='lines':
            draw_lines(d,W/2,y,o[1],o[2],o[3],o[4])
        elif k=='rule':
            yy=y+o[2]
            d.line([(W/2-o[1]/2,yy),(W/2+o[1]/2,yy)], fill=GOLD, width=o[2])
        y+=o[-1]
    return top, total

def feed(items, cta, path_name, handle=True, kicker_top=None, seed=7):
    W,H=1080,1350; ss=2; Wp,Hp=W*ss,H*ss
    im=base_canvas(Wp,Hp,glow=(0.5,0.44),seed=seed)
    celestial_rays(im, Wp*0.5, Hp*0.46, Wp*0.30, Wp*0.62, 9)
    stack(im, items, band=(0.16,0.80), ss=ss)
    d=ImageDraw.Draw(im)
    f=fit_wrap('Nunito-var.ttf','SemiBold',cta,Wp*0.80,38*ss,2,30*ss)[0]
    ls=wrap(f,cta,Wp*0.80)
    hh=draw_lines(d,Wp/2,Hp*0.845,ls,f,TERRA,f.size*1.32)
    if handle:
        fh=fit('Nunito-var.ttf','SemiBold',HANDLE,Wp*0.5,26*ss)
        draw_tracked(d,Wp/2,Hp*0.935,HANDLE,fh,(51,36,29),fh.size*0.06)
    hairline_frame(im)
    return finish(im, path_name, (W,H))
