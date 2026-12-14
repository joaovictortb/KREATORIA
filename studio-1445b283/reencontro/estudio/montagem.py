"""Etapa MONTAGEM: imagens/clipes + narração + legenda palavra a palavra + música ambiente -> vídeo final.
Uso: python -m estudio.montagem <serie> <parte> [--formatos vertical,horizontal]

Linha do tempo em quadros inteiros: cada cena começa num quadro exato e o áudio recebe o silêncio que falta
até esse quadro, então imagem, legenda e voz não escorregam. Cena com clipe (pN/clips) usa a animação;
sem clipe, movimento lento de câmera, variando de uma cena para a outra.
Áudio: narração + música baixa que abaixa sozinha quando o narrador fala, volume final em -14 LUFS (padrão das redes).
Saída: pN/<slug>_parteN_<formato>.mp4. Só CPU (ffmpeg): não usa a trava da placa.
"""
import argparse, json, math, os, shutil, subprocess

from .serie import Serie

FPS = 30
FONTE_CARTAO = r"C:\Windows\Fonts\georgiab.ttf"   # serifada, combina com o tom bíblico
# fundo do cartão 0x32230f: marrom escuro acima do limiar do blackdetect da conferência
SALA = "aecho=0.8:0.6:35|60:0.12|0.07"   # eco de sala bem discreto
PAUSA = 0.6          # segundos de respiro depois de cada frase: narração pausada
CARTAO_SOBRA = 0.8   # o cartão final fica um pouco mais que a fala dele
FORMATOS = {"vertical": ("v", 1080, 1920), "horizontal": ("h", 1920, 1080)}
DOURADO, BRANCO = "&H0047C8FF&", "&HFFFFFF&"   # ASS usa BGR: dourado = #FFC847
MOVIMENTOS = [  # câmera lenta para cenas sem clipe; cenas seguidas nunca repetem o movimento
    ("min(zoom+0.0010,1.15)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),                   # aproxima
    ("if(eq(on,0),1.15,max(zoom-0.0010,1.0))", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),  # afasta
    ("1.12", "(iw-iw/zoom)*on/{F}", "ih/2-(ih/zoom/2)"),                                # panorâmica
    ("1.12", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*(1-on/{F})"),                            # sobe
]


def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def ff(args, cwd=None):
    subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, check=True, cwd=cwd)


def ass_time(s):
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def linha_do_tempo(s, n, P):
    tempos = {t["n"]: t for t in json.load(open(os.path.join(P, "tempos.json"), encoding="utf-8"))}
    segs, t = [], 0.0
    for c in s.roteiro(n):
        wav = os.path.join(P, "voz", f"cena{c['n']:02d}.wav")
        d = dur(wav)
        quadros = math.ceil((d + PAUSA) * FPS)
        segs.append({"n": c["n"], "ref": s.ref_extenso(c["ref"]), "t0": t, "t1": t + quadros / FPS, "quadros": quadros,
                     "pausa": quadros / FPS - d, "wav": wav, "palavras": tempos[c["n"]]["palavras"], "display": c["frase"].split()})
        t += quadros / FPS
    cartao = os.path.join(P, "voz", "cartao.wav")
    q_cartao = math.ceil((dur(cartao) + CARTAO_SOBRA) * FPS)
    return segs, cartao, q_cartao, t + q_cartao / FPS


LEGENDA = "frase"   # "frase": frase inteira na tela | "curta": uma linha de 3-4 palavras, estilo TikTok (protótipo 10/12)
PALAVRAS_POR_BLOCO, CARACTERES_POR_BLOCO = 4, 22


def blocos(palavras, maximo=PALAVRAS_POR_BLOCO, limite=CARACTERES_POR_BLOCO):
    """Agrupa as palavras em blocos curtos de uma linha; quebra também depois de pontuação."""
    grupos, atual = [], []
    for i, w in enumerate(palavras):
        texto = " ".join(x for _, x in atual + [(i, w)])
        if atual and (len(atual) >= maximo or len(texto) > limite):
            grupos.append(atual); atual = []
        atual.append((i, w))
        if w[-1:] in ",.;:!?":
            grupos.append(atual); atual = []
    if atual:
        grupos.append(atual)
    return grupos


def legenda_curta(linhas, s, H):
    """Uma linha por vez; a palavra dita fica dourada e cresce um pouco."""
    ws = s["palavras"]
    disp = s["display"] if len(s["display"]) == len(ws) else [x["w"] for x in ws]
    for grupo in blocos(disp):
        for i, _ in grupo:
            ini = s["t0"] + ws[i]["t"]
            fim = s["t0"] + ws[i + 1]["t"] if i + 1 < len(ws) else s["t1"] - PAUSA / 2
            txt = " ".join(("{\\c" + DOURADO + "\\fscx112\\fscy112}" + d + "{\\c" + BRANCO + "\\fscx100\\fscy100}") if j == i else d
                           for j, d in grupo)
            linhas.append(f"Dialogue: 1,{ass_time(ini)},{ass_time(fim)},Curta,,0,0,0,,{txt}\n")


def legenda(path, W, H, segs):
    vert = H > W
    fs_sub, mv, fs_ref = (74, 380, 52) if vert else (52, 70, 40)
    linhas = [f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Sub,Arial,{fs_sub},{BRANCO},{DOURADO},&H00000000&,&H80000000&,-1,0,1,4,1,2,60,60,{mv},1
Style: Ref,Arial,{fs_ref},{DOURADO},{DOURADO},&H00000000&,&HB4000000&,-1,0,3,0,0,8,40,40,40,1
Style: Curta,Arial Black,{int(fs_sub * 1.15)},{BRANCO},{DOURADO},&H00000000&,&H00000000&,-1,0,1,7,3,2,40,40,{int(H * 0.30) if vert else 110},1
Style: Ass,Arial,{int(fs_ref * 0.7)},&H00FFFFFF&,&H00FFFFFF&,&H00000000&,&H66000000&,-1,0,3,0,0,3,30,30,30,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""]
    for s in segs:
        linhas.append(f"Dialogue: 0,{ass_time(s['t0'])},{ass_time(s['t1'])},Ref,,0,0,0,,{{\\an8}} {s['ref']} \n")
        linhas.append(f"Dialogue: 0,{ass_time(s['t0'])},{ass_time(s['t1'])},Ass,,0,0,0,,{{\\an3}}@reencontroemfamilia\n")
        if LEGENDA == "curta":
            legenda_curta(linhas, s, H); continue
        ws = s["palavras"]
        disp = s["display"] if len(s["display"]) == len(ws) else [x["w"] for x in ws]
        for i, w in enumerate(ws):   # frase inteira na tela; a palavra dita fica dourada
            ini = s["t0"] + w["t"]
            fim = s["t0"] + ws[i + 1]["t"] if i + 1 < len(ws) else s["t1"] - PAUSA / 2
            txt = " ".join(("{\\c" + DOURADO + "}" + d + "{\\c" + BRANCO + "}") if j == i else d for j, d in enumerate(disp))
            linhas.append(f"Dialogue: 1,{ass_time(ini)},{ass_time(fim)},Sub,,0,0,0,,{txt}\n")
    open(path, "w", encoding="utf-8-sig").write("".join(linhas))


def segmento(P, TMP, nome, k, W, H, s):
    n, frames = s["n"], s["quadros"]
    seg = os.path.join(TMP, f"{nome}_{n:02d}.mp4")
    clip = os.path.join(P, "clips", f"cena{n:02d}_{k}.mp4")
    if os.path.exists(clip):   # animação: estica até cobrir a fala e sobe a resolução com nitidez
        lento = max(1.0, (frames / FPS) / dur(clip))
        vf = (f"setpts={lento:.4f}*PTS,fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
              f"crop={W}:{H},unsharp=5:5:0.6,tpad=stop_mode=clone:stop_duration=3,format=yuv420p")
        ff(["-i", clip, "-vf", vf, "-frames:v", str(frames), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "16", seg])
    else:
        img = os.path.join(P, "img", f"cena{n:02d}_{k}.png")
        z, x, y = (v.replace("{F}", str(frames)) for v in MOVIMENTOS[(n - 1) % len(MOVIMENTOS)])
        vf = (f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase:flags=lanczos,crop={W * 2}:{H * 2},"
              f"zoompan=z='{z}':d={frames}:x='{x}':y='{y}':s={W}x{H}:fps={FPS},format=yuv420p")
        ff(["-loop", "1", "-i", img, "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-preset", "medium", "-crf", "16", seg])
    return seg


def cartao(s, n, TMP, nome, W, H, quadros):
    out = os.path.join(TMP, f"{nome}_cartao.mp4")
    tams = [min(int(H * 0.055), int(W * 0.07)), min(int(H * 0.06), int(W * 0.064)),
            min(int(H * 0.034), int(W * 0.05)), min(int(H * 0.034), int(W * 0.05))]
    # fonte copiada para TMP: drawtext roda com cwd=TMP e caminho com "C:" exigiria escapes (sem ela cai na monoespaçada)
    shutil.copyfile(FONTE_CARTAO, os.path.join(TMP, "fonte_cartao.ttf"))
    fil, y = [], int(H * 0.28)
    for i, (txt, tam) in enumerate(zip(s.cartao_linhas(n), tams)):   # textos em arquivo: sem escapar caracteres
        open(os.path.join(TMP, f"{nome}_cartao_{i}.txt"), "w", encoding="utf-8").write(txt)
        fil.append(f"drawtext=fontfile=fonte_cartao.ttf:textfile={nome}_cartao_{i}.txt:fontcolor=0xC8A047:fontsize={tam}:x=(w-text_w)/2:y={y}")
        y += int(tam * 2.0)
    fil.append(f"fade=t=in:st=0:d=0.5")
    ff(["-f", "lavfi", "-i", f"color=c=0x32230f:s={W}x{H}:r={FPS}", "-frames:v", str(quadros), "-vf", ",".join(fil),
        "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", os.path.basename(out)], cwd=TMP)
    return out


def narracao_continua(TMP, segs, arq_cartao):
    lst = os.path.join(TMP, "audio.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for s in segs:
            pausa = os.path.join(TMP, f"silencio_{s['n']:02d}.wav")
            ff(["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{s['pausa']:.4f}", pausa])
            f.write(f"file '{s['wav'].replace(chr(92), '/')}'\nfile '{pausa.replace(chr(92), '/')}'\n")
        f.write(f"file '{arq_cartao.replace(chr(92), '/')}'\n")
    out = os.path.join(TMP, "narracao.wav")
    # reverberação curta de sala sobre a narração inteira: cola as falas numa só "gravação"
    ff(["-f", "concat", "-safe", "0", "-i", lst, "-af", SALA, "-ac", "2", "-ar", "44100", out])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("serie"); ap.add_argument("parte", type=int); ap.add_argument("--formatos", default="vertical,horizontal")
    a = ap.parse_args()
    s = Serie.abrir(a.serie); P = s.parte(a.parte)
    TMP = os.path.join(P, "seg"); os.makedirs(TMP, exist_ok=True)
    segs, arq_cartao, q_cartao, total = linha_do_tempo(s, a.parte, P)
    narr = narracao_continua(TMP, segs, arq_cartao)
    for nome in a.formatos.split(","):
        k, W, H = FORMATOS[nome]
        partes = [segmento(P, TMP, nome, k, W, H, x) for x in segs] + [cartao(s, a.parte, TMP, nome, W, H, q_cartao)]
        lista = os.path.join(TMP, f"{nome}_lista.txt")
        open(lista, "w", encoding="utf-8").write("".join(f"file '{p.replace(chr(92), '/')}'\n" for p in partes))
        ff(["-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", os.path.join(TMP, f"{nome}_cat.mp4")])
        legenda(os.path.join(TMP, f"{nome}.ass"), W, H, segs)
        out = os.path.join(P, f"{s.slug}_parte{a.parte}_{nome}.mp4")
        audio = (f"[1:a]apad[nar];[nar]asplit[n1][n2];"
                 f"[2:a]volume=0.30,afade=t=in:d=1.5,afade=t=out:st={max(0, total - 2.5):.2f}:d=2.5[mus];"
                 f"[mus][n1]sidechaincompress=threshold=0.03:ratio=6:attack=80:release=600[duck];"
                 f"[duck][n2]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]")
        # sem fade de entrada: o 1º quadro vira a capa no Facebook/TikTok (com fade ficava preta, 12/12)
        video = f"[0:v]ass={nome}.ass,vignette=PI/6[v]"
        ff(["-i", f"{nome}_cat.mp4", "-i", "narracao.wav", "-stream_loop", "-1", "-i", s.musica,
            "-filter_complex", video + ";" + audio, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart", "-t", f"{total:.3f}", out], cwd=TMP)
        print(f"montagem: {out} ({total:.2f} s)", flush=True)


if __name__ == "__main__":
    main()
