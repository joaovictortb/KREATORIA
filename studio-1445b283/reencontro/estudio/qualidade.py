"""Filtros de qualidade do fluxo.

folha_revisao: uma folha com cada imagem e a frase que o narrador diz nela, para conferir se a imagem
               mostra exatamente o que é dito. O fluxo para até pN/imagens_aprovadas.txt existir.
conferir_video: checa o vídeo final (duração, resolução, volume em LUFS, quadros pretos). Reprovado = erro.
"""
import json, os, re, subprocess, textwrap

from PIL import Image, ImageDraw, ImageFont

from .serie import Serie

LUFS_ALVO, LUFS_TOLERANCIA = -14.0, 1.5


def folha_revisao(s: Serie, n: int, formato="v"):
    """Uma linha por cena: a frase narrada à esquerda e os candidatos (c1, c2, ...) lado a lado."""
    P = s.parte(n)
    cenas = s.roteiro(n)
    pasta = os.path.join(P, "img", "candidatos")
    ks = sorted({int(re.search(r"_c(\d+)\.png$", a).group(1)) for a in os.listdir(pasta) if a.endswith(".png")}) if os.path.isdir(pasta) else [1]
    lado_w, lado_h = (260, 380) if formato == "v" else (380, 260)
    texto_w = 300
    folha = Image.new("RGB", (texto_w + len(ks) * lado_w, len(cenas) * (lado_h + 10)), (20, 16, 10))
    d = ImageDraw.Draw(folha)
    fonte = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 19)
    peq = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26)
    anim = {k for k, c in s.cenas(n).items() if c.get("anima")}
    for i, c in enumerate(cenas):
        y = i * (lado_h + 10)
        rotulo = f"Cena {c['n']}{' (animada)' if c['n'] in anim else ''}\n\n" + "\n".join(textwrap.wrap(c["frase"], 24))
        d.multiline_text((12, y + 12), rotulo, font=fonte, fill=(240, 220, 170))
        for j, k in enumerate(ks):
            arq = os.path.join(pasta, f"cena{c['n']:02d}_{formato}_c{k}.png")
            x = texto_w + j * lado_w
            if os.path.exists(arq):
                folha.paste(Image.open(arq).convert("RGB").resize((lado_w - 6, lado_h)), (x, y))
            d.text((x + 8, y + 6), f"c{k}", font=peq, fill=(255, 200, 70), stroke_width=3, stroke_fill=(0, 0, 0))
    out = os.path.join(P, f"revisao_imagens_{formato}.jpg")
    folha.save(out, quality=88)
    return out


def _ffprobe(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", arq],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def conferir_video(arq, largura, altura, duracao_esperada=None):
    """Devolve lista de problemas (vazia = aprovado)."""
    problemas = []
    info = _ffprobe(arq)
    v = next(x for x in info["streams"] if x["codec_type"] == "video")
    if (v["width"], v["height"]) != (largura, altura):
        problemas.append(f"resolução {v['width']}x{v['height']}, esperado {largura}x{altura}")
    if not any(x["codec_type"] == "audio" for x in info["streams"]):
        problemas.append("sem áudio")
    dur = float(info["format"]["duration"])
    if duracao_esperada and abs(dur - duracao_esperada) > 0.3:
        problemas.append(f"duração {dur:.2f} s, esperado {duracao_esperada:.2f} s")
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", arq, "-vf", "blackdetect=d=0.5:pic_th=0.97", "-af", "ebur128",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    if lufs and abs(float(lufs[-1]) - LUFS_ALVO) > LUFS_TOLERANCIA:
        problemas.append(f"volume {lufs[-1]} LUFS, alvo {LUFS_ALVO}")
    for ini, fim in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log):
        problemas.append(f"tela preta de {float(ini):.1f} s a {float(fim):.1f} s")
    return problemas
