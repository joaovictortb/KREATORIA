# -*- coding: utf-8 -*-
"""Monta a parte N (vertical 1080x1920 e horizontal 1920x1080).
Entrada: pN/voz/cenaXX.mp3, pN/tempos.json (palavras), pN/img/cenaXX_vK_{v,h}.png.
Escolha da imagem: pN/escolha.json  {"01": 2, ...} (padrão: variação 1).
Saída: pN/jonas_parteN_{vertical,horizontal}_semmusica.mp4 (depois mix_pad_ambiente adiciona a música).
Uso: python build_p.py N"""
import math, os, sys, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from parse_parte import parse
N = int(sys.argv[1]); P = os.path.join(HERE, f"p{N}"); TMP = os.path.join(P, "seg"); os.makedirs(TMP, exist_ok=True)
cenas = parse(N); tempos = {t["n"]: t for t in json.load(open(os.path.join(P, "tempos.json"), encoding="utf-8"))}
escolha = json.load(open(os.path.join(P, "escolha.json"))) if os.path.exists(os.path.join(P, "escolha.json")) else {}
GAP, CARD, FPS = 0.25, 4.0, 30
FORMATOS = {"vertical": ("v", 1080, 1920), "horizontal": ("h", 1920, 1080)}
DOURADO, BRANCO = "&H0047C8FF&", "&HFFFFFF&"   # ASS usa BGR: dourado = #FFC847

def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())

def ff(args):
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, check=True)

def ass_time(s):
    h = int(s // 3600); m = int(s % 3600 // 60); return f"{h}:{m:02d}:{s % 60:05.2f}"

def make_ass(path, W, H, segs):
    vert = H > W
    fs_sub = 74 if vert else 52; mv = 380 if vert else 70; fs_ref = 52 if vert else 40
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Sub,Arial,{fs_sub},{BRANCO},{DOURADO},&H00000000&,&H80000000&,-1,0,1,4,1,2,60,60,{mv},1
Style: Ref,Arial,{fs_ref},&H0047C8FF&,&H0047C8FF&,&H00000000&,&HB4000000&,-1,0,3,0,0,8,40,40,40,1
Style: Ass,Arial,{int(fs_ref*0.7)},&H00FFFFFF&,&H00FFFFFF&,&H00000000&,&H66000000&,-1,0,3,0,0,3,30,30,30,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    lines = [head]
    for s in segs:
        ref = s["ref"]
        if ref:  # só a referência bíblica no topo, dentro de faixa escura
            lines.append(f"Dialogue: 0,{ass_time(s['t0'])},{ass_time(s['t1'])},Ref,,0,0,0,,{{\an8}} {ref} \n")
        lines.append(f"Dialogue: 0,{ass_time(s['t0'])},{ass_time(s['t1'])},Ass,,0,0,0,,{{\an3}}@reencontroemfamilia\n")
        # frase inteira na tela; a palavra que está sendo dita fica dourada
        ws_all = s["palavras"]
        disp = s["display"] if len(s["display"]) == len(ws_all) else [x["w"] for x in ws_all]
        for i, w in enumerate(ws_all):
            ws = s["t0"] + w["t"]
            we = s["t0"] + ws_all[i + 1]["t"] if i + 1 < len(ws_all) else s["t1"] - GAP
            parts = []
            for j, x in enumerate(ws_all):
                if j == i:
                    parts.append("{\\c&H0047C8FF&}" + disp[j] + "{\\c&HFFFFFF&}")
                else:
                    parts.append(disp[j])
            txt = " ".join(parts)
            lines.append(f"Dialogue: 1,{ass_time(ws)},{ass_time(we)},Sub,,0,0,0,,{txt}\n")
    open(path, "w", encoding="utf-8-sig").write("".join(lines))

# referência da parte inteira (ex.: "Jonas 1:4-15"): aparece no topo de TODAS as cenas, inclusive gancho e cartão
_refs = [c["ref"] for c in cenas if c["ref"].startswith("Jn ")]
def _faixa(refs):
    cap = refs[0][3:].split(":")[0]
    ini = refs[0][3:].split(":")[1].split("-")[0]
    fim = refs[-1][3:].split(":")[1].split("-")[-1]
    return f"Jonas {cap}:{ini}-{fim}"
FAIXA = _faixa(_refs)

# 1) áudio da narração (uma faixa só, com pausas entre as cenas)
audio_parts, segs, t = [], [], 0.0
def audio_da(nome):
    """Prefere o .wav do Voice Studio (sem enchimento de mp3, que atrasava a legenda); .mp3 só nas partes antigas."""
    wav = os.path.join(P, "voz", nome + ".wav")
    return wav if os.path.exists(wav) else os.path.join(P, "voz", nome + ".mp3")

# Linha do tempo em quadros inteiros: cada cena começa num quadro exato e o áudio recebe o silêncio que
# falta até esse quadro. Assim imagem, legenda e voz não escorregam ao longo do vídeo.
for c in cenas:
    mp3 = audio_da(f"cena{c['n']:02d}")
    d = dur(mp3)
    quadros = math.ceil((d + GAP) * FPS)
    audio_parts.append(mp3)
    ref_txt = ("Jonas " + c["ref"][3:]) if c["ref"].startswith("Jn ") else FAIXA   # sem etiquetas internas; gancho mostra a faixa da parte
    segs.append({"n": c["n"], "ref": ref_txt, "t0": t, "t1": t + quadros / FPS, "d": d, "quadros": quadros,
                 "pausa": quadros / FPS - d, "palavras": tempos[c["n"]]["palavras"], "mp3": mp3, "display": c["frase"].split()})
    t += quadros / FPS
narr_total = t
card_t0 = t
CARD_MP3 = audio_da("cartao")
if not os.path.exists(CARD_MP3):
    CARD_MP3 = os.path.join(P, "voz", "cartao_sem_narracao.mp3")
CARD_QUADROS = math.ceil((dur(CARD_MP3) + 0.8) * FPS)
CARD_D = CARD_QUADROS / FPS
t += CARD_D
total = t
# concat de áudio: mp3 de cada cena + silêncio de GAP
lst = os.path.join(TMP, "audio.txt")
with open(lst, "w", encoding="utf-8") as f:
    for s in segs:
        pausa = os.path.join(TMP, f"silencio_{s['n']:02d}.wav")
        ff(["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{s['pausa']:.4f}", pausa])
        f.write(f"file '{os.path.abspath(s['mp3']).replace(chr(92), '/')}'\n")
        f.write(f"file '{os.path.abspath(pausa).replace(chr(92), '/')}'\n")
with open(lst, "a", encoding="utf-8") as f:
    f.write("file '%s'\n" % os.path.abspath(CARD_MP3).replace(chr(92), "/"))
ff(["-f", "concat", "-safe", "0", "-i", lst, "-ac", "2", "-ar", "44100", os.path.join(TMP, "narr.wav")])

for nome, (k, W, H) in FORMATOS.items():
    # 2) segmentos de vídeo (imagem com zoom lento, uma por cena)
    parts = []
    for s in segs:
        n = s["n"]; var = escolha.get(f"{n:02d}", 1)
        img = os.path.join(P, "img", f"cena{n:02d}_v{var}_{k}.png")
        frames = s["quadros"]
        seg = os.path.join(TMP, f"{nome}_{n:02d}.mp4")
        vf = (f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"zoompan=z='min(zoom+0.0009,1.12)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},"
              f"format=yuv420p")
        ff(["-loop", "1", "-i", img, "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "medium", "-crf", "18", seg])
        parts.append(seg)
    # cartão final
    # cartão final: referência, gancho e CTA (textos em arquivos, para não escapar caracteres do ffmpeg)
    card = os.path.join(TMP, f"{nome}_card.mp4")
    linhas = [FAIXA, ("Continua na parte %d" % (N + 1)) if N < 5 else "Fim da série", "Manda para quem precisa", "ouvir isso hoje. Comente amém."]
    # tamanhos maiores e fonte em negrito (Arial Bold) para ficar legível no celular
    tams = [min(int(H * 0.055), int(W * 0.07)), min(int(H * 0.068), int(W * 0.075)), min(int(H * 0.034), int(W * 0.05)), min(int(H * 0.034), int(W * 0.05))]
    fil, y = [], int(H * 0.28)
    for i, (txt, f_) in enumerate(zip(linhas, tams)):
        open(os.path.join(TMP, f"{nome}_card_{i}.txt"), "w", encoding="utf-8").write(txt)
        fil.append("drawtext=fontfile=arialbd.ttf:textfile=%s_card_%d.txt:fontcolor=0xC8A047:fontsize=%d:x=(w-text_w)/2:y=%d" % (nome, i, f_, y))
        y += int(f_ * 2.0)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x1a1208:s={W}x{H}:r={FPS}", "-frames:v", str(CARD_QUADROS),
        "-vf", ",".join(fil), "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", os.path.abspath(card)], cwd=TMP, check=True)
    parts.append(card)
    cl = os.path.join(TMP, f"{nome}_v.txt")
    open(cl, "w", encoding="utf-8").write("".join(f"file '{os.path.abspath(p).replace(chr(92), '/')}'\n" for p in parts))
    cat = os.path.join(TMP, f"{nome}_cat.mp4")
    ff(["-f", "concat", "-safe", "0", "-i", cl, "-c", "copy", cat])
    # 3) legendas ASS dentro do vídeo + narração
    ass = os.path.join(TMP, f"{nome}.ass")
    make_ass(ass, W, H, segs)
    out = os.path.join(P, f"jonas_parte{N}_{nome}_semmusica.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{nome}_cat.mp4", "-i", "narr.wav", "-vf", f"ass={nome}.ass",
        "-map", "0:v", "-map", "1:a", "-af", "apad", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
        "-t", "%.3f" % total, os.path.abspath(out)], cwd=TMP, check=True)
    print(out, round(total, 2), "s")
print("ok")
