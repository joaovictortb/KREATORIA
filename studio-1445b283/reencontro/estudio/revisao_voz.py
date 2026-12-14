# -*- coding: utf-8 -*-
"""Revisão das narrações: corte no fim/início, última palavra, entonação e emoção de cada fala.

Uso:  python -m estudio.revisao_voz <pasta da parte> [--sem-whisper]
      python -m estudio.revisao_voz --todas            (todas as partes com voz/)
Ex.:  python -m estudio.revisao_voz filho-prodigo/p1

Lê as falas de pN/voz: blocoNN.wav (texto em pN/tempos_blocos.json) ou cenaNN.wav (texto em pN/tempos.json).
Grava pN/revisao_voz.json e pN/revisao_voz.html (página para ouvir cada fala com os avisos ao lado).
Sai com código 1 se alguma fala tiver problema GRAVE (voz cortada, palavra faltando, texto errado).

O que é medido (tudo local, sem custo):
  - corte: a voz ainda está forte nos últimos 30 ms do arquivo ou a última palavra termina colada no fim.
  - palavras: o Whisper ouve a fala; compara com o roteiro e confere se a ÚLTIMA palavra saiu inteira.
  - entonação: variação da altura da voz (semitons). Pouca variação = voz monótona, sem emoção.
  - final de frase: pergunta deve subir no fim; afirmação não deve subir.
  - ritmo: palavras por segundo (corrido demais ou arrastado demais).
  - emoção esperada pelo texto (triste, alegre, forte, pergunta) comparada com a voz. É um indício:
    o ouvido do @revisor/João decide.
"""
import argparse, difflib, html, json, os, re, sys, unicodedata

import numpy as np

SR = 16000
QUADRO = 0.02            # 20 ms
CAUDA_MINIMA = 0.08      # respiro mínimo depois da última palavra (s)
SAIDA_CORTADA = -15.0    # voz ainda acima disso (dB vs fala) quando o som some = cortada (corte seco: -2 a -12)
SAIDA_RAPIDA = -25.0     # entre -15 e -25: termina rápido mas inteira (VoxCPM2 + descida de 150 ms) = ouvir
ENTRADA_ABRUPTA = -6.0   # voz já neste nível no 1º som = começo abrupto
MONOTONA_ST = 1.6        # desvio da altura abaixo disso = monótona
RITMO_RAPIDO, RITMO_LENTO = 3.2, 1.6   # palavras por segundo (do 1º ao último som de voz)
TEXTO_MINIMO = 0.80      # semelhança mínima entre o que foi dito e o roteiro

TRISTE = ("fome", "chor", "lágrim", "perd", "mort", "angúst", "sozinh", "trist", "porcos", "pequei", "afast",
          "dor", "medo", "tempestade", "fugi", "fuga", "escur", "afund", "cova", "prisão", "viúv")
ALEGRE = ("festa", "alegr", "achado", "abraç", "beij", "glória", "louv", "vitória", "salv", "reviveu",
          "bênção", "graça", "amor", "luz", "anel", "melhor roupa", "perdo")


def _norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in w if unicodedata.category(c) != "Mn")).strip()


def _palavras(texto):
    return [p for p in (_norm(x) for x in texto.split()) if p]


# ---------------------------------------------------------------- medidas de sinal
def niveis_db(y, quadro=QUADRO):
    n = int(quadro * SR)
    k = len(y) // n
    if k == 0:
        return np.array([-120.0])
    q = y[:k * n].reshape(k, n)
    return 20 * np.log10(np.sqrt((q * q).mean(1)) + 1e-9)


def limiar_fala(db):
    """Quadros com voz: acima de max(-45 dB, pico-30 dB)."""
    return max(-45.0, float(np.percentile(db, 95)) - 30.0)


def medir_pontas(y):
    """Como a voz entra e sai do arquivo.

    Corte = no último instante com som (acima de -60 dB) a voz ainda estava forte (perto do nível da fala)
    e caiu para o silêncio de uma vez, em vez de decair. É o que se ouve como "voz cortada no final"."""
    db = niveis_db(y)
    lim = limiar_fala(db)
    fala = np.where(db > lim)[0]
    dur = len(y) / SR
    if not len(fala):
        return {"duracao": round(dur, 2), "sem_voz": True}
    voz_med = float(np.median(db[fala]))
    d10 = niveis_db(y, 0.01)
    som = np.where(d10 > -60)[0]
    ult, pri = int(som[-1]), int(som[0])
    nivel_saida = float(d10[max(pri, ult - 2):ult + 1].max())     # últimos 30 ms com som
    nivel_entrada = float(d10[pri:pri + 2].max())                  # primeiros 20 ms com som
    return {
        "duracao": round(dur, 2),
        "cauda": round(dur - (fala[-1] + 1) * QUADRO, 3),          # silêncio depois da última voz
        "entrada": round(fala[0] * QUADRO, 3),                       # silêncio antes da primeira voz
        "saida_rel_db": round(nivel_saida - voz_med, 1),             # nível da voz quando o som some
        "entrada_rel_db": round(nivel_entrada - voz_med, 1),
        "saturado": int(np.sum(np.abs(y) >= 0.999)),
        "voz_db": round(voz_med, 1),
        "dinamica_db": round(float(np.std(db[fala])), 1),
        "segundos_fala": round((fala[-1] - fala[0] + 1) * QUADRO, 2),  # do 1º ao último som de voz
    }


def contorno_f0(y, passo=0.01, jan=0.04):
    """Altura da voz (Hz) a cada 10 ms por autocorrelação; 0 onde não há voz."""
    n, h = int(jan * SR), int(passo * SR)
    lo, hi = SR // 300, SR // 60
    alturas = []
    for i in range(0, max(0, len(y) - n), h):
        q = y[i:i + n] - y[i:i + n].mean()
        e = float(np.sqrt(np.mean(q * q)))
        if e < 0.015:
            alturas.append(0.0)
            continue
        ac = np.correlate(q, q, "full")[n - 1:]
        k = lo + int(np.argmax(ac[lo:hi]))
        alturas.append(SR / k if ac[k] > 0.35 * ac[0] else 0.0)
    return np.array(alturas)


def medir_entonacao(f0):
    voz = f0[f0 > 0]
    if len(voz) < 15:
        return {"f0_mediano": None}
    med = float(np.median(voz))
    st = 12 * np.log2(voz / med)
    st = st[np.abs(st) < 12]                      # descarta erros de oitava
    idx = np.where(f0 > 0)[0]
    fim = f0[idx[-min(30, len(idx)):]]             # últimos ~300 ms com voz
    corpo = f0[idx[:max(1, len(idx) - 30)]]
    subida = 12 * np.log2(np.median(fim) / np.median(corpo)) if len(corpo) else 0.0
    return {"f0_mediano": round(med, 1), "variacao_st": round(float(np.std(st)), 2),
            "final_st": round(float(subida), 2)}


# ---------------------------------------------------------------- texto e emoção
def emocao_esperada(texto):
    t = texto.lower()
    if texto.strip().endswith("?"):
        return "pergunta"
    if "!" in texto:
        return "forte"
    tr = sum(1 for k in TRISTE if k in t)
    al = sum(1 for k in ALEGRE if k in t)
    if tr > al:
        return "triste"
    if al > tr:
        return "alegre"
    return "neutra"


def comparar_texto(esperado, ouvidas):
    """Semelhança roteiro x ouvido e se a última palavra do roteiro foi ouvida no fim."""
    e = _palavras(esperado)
    o = [parte for w, _, _ in ouvidas for parte in _norm(w).split() if parte]
    sim = difflib.SequenceMatcher(None, e, o).ratio() if e else 1.0
    ultima = e[-1] if e else ""
    fim_ouvido = o[-3:]
    ultima_ok = bool(not ultima) or any(difflib.SequenceMatcher(None, ultima, x).ratio() >= 0.75 for x in fim_ouvido)
    return {"semelhanca": round(sim, 2), "ultima_palavra": ultima, "ultima_ok": ultima_ok,
            "ouvido": " ".join(w for w, _, _ in ouvidas).strip()}


# ---------------------------------------------------------------- veredito
def avaliar(fala, ref_parte):
    """Problemas (graves) e avisos de uma fala já medida. ref_parte = medianas da parte inteira."""
    graves, avisos = [], []
    p, ent, txt = fala["pontas"], fala["entonacao"], fala.get("texto_ouvido")
    if p.get("sem_voz"):
        return ["arquivo sem voz"], []
    if p["saida_rel_db"] > SAIDA_CORTADA:
        graves.append(f"voz cortada no fim: o som some quando a voz ainda está a {p['saida_rel_db']} dB do normal "
                      f"(devia decair até < {SAIDA_CORTADA} dB antes do silêncio)")
    elif p["saida_rel_db"] > SAIDA_RAPIDA:
        avisos.append(f"fim rápido: a voz some a {p['saida_rel_db']} dB do normal (não é corte seco; ouvir a última sílaba)")
    elif p["cauda"] < CAUDA_MINIMA:
        avisos.append(f"fim muito colado: só {int(p['cauda'] * 1000)} ms de respiro depois da última palavra")
    if p["entrada_rel_db"] > ENTRADA_ABRUPTA:
        avisos.append("começo abrupto (a voz já entra forte, sem ataque natural)")
    if p["saturado"] > 20:
        avisos.append(f"áudio estourado em {p['saturado']} amostras")
    if txt:
        if txt["semelhanca"] < TEXTO_MINIMO:
            graves.append(f"texto diferente do roteiro ({int(txt['semelhanca'] * 100)}% igual)")
        if not txt["ultima_ok"]:
            graves.append(f"última palavra \"{txt['ultima_palavra']}\" não saiu inteira")
        if txt.get("fim_palavra_colado"):
            graves.append("a última palavra termina colada no fim do arquivo")
    if ent.get("f0_mediano"):
        if ent["variacao_st"] < MONOTONA_ST:
            avisos.append(f"voz monótona (variação {ent['variacao_st']} semitons; bom ≥ {MONOTONA_ST})")
        emo = fala["emocao"]
        if emo == "pergunta" and ent["final_st"] < 0.8:
            avisos.append("pergunta sem subida no fim (soa como afirmação)")
        if emo != "pergunta" and ent["final_st"] > 2.5:
            avisos.append("afirmação subindo no fim (soa como pergunta)")
        if ref_parte.get("f0") and emo == "triste" and ent["f0_mediano"] > ref_parte["f0"] * 1.06:
            avisos.append("texto triste com voz mais alta/aguda que o resto (falta peso)")
        if ref_parte.get("var") and emo in ("alegre", "forte") and ent["variacao_st"] < ref_parte["var"] * 0.9:
            avisos.append("texto alegre/forte com voz mais apagada que o resto (falta vida)")
    if fala.get("ritmo"):
        if fala["ritmo"] > RITMO_RAPIDO:
            avisos.append(f"corrido demais ({fala['ritmo']} palavras/s)")
        elif fala["ritmo"] < RITMO_LENTO:
            avisos.append(f"arrastado ({fala['ritmo']} palavras/s)")
    if p["dinamica_db"] < 2.0:
        avisos.append("volume chapado (sem ênfase nas palavras importantes)")
    return graves, avisos


# ---------------------------------------------------------------- arquivos
def falas_da_parte(pasta):
    """[(arquivo, texto, rótulo)] a partir de tempos_blocos.json (blocos) ou tempos.json (cenas)."""
    voz = os.path.join(pasta, "voz")
    saida = []
    blocos = os.path.join(pasta, "tempos_blocos.json")
    if os.path.exists(blocos):
        for b in json.load(open(blocos, encoding="utf-8")):
            arq = os.path.join(voz, f"bloco{int(b['b']):02d}.wav")
            if os.path.exists(arq):
                saida.append((arq, b.get("texto", ""), f"bloco {b['b']}" + (f" · {b['titulo']}" if b.get("titulo") else "")))
    if not saida and os.path.exists(os.path.join(pasta, "tempos.json")):
        for c in json.load(open(os.path.join(pasta, "tempos.json"), encoding="utf-8")):
            arq = os.path.join(voz, f"cena{int(c['n']):02d}.wav")
            if os.path.exists(arq):
                saida.append((arq, c.get("frase", ""), f"cena {c['n']}"))
    cartao = os.path.join(voz, "cartao.wav")
    if os.path.exists(cartao):
        saida.append((cartao, "", "cartão final"))
    return saida


def revisar_parte(pasta, usar_whisper=True):
    from .alinhar import audio_16k
    ouvir = None
    if usar_whisper:
        from .alinhar import ouvir
    falas = []
    for arq, texto, rotulo in falas_da_parte(pasta):
        y = audio_16k(arq)
        pontas = medir_pontas(y)
        ent = medir_entonacao(contorno_f0(y))
        fala = {"arquivo": os.path.relpath(arq, pasta).replace("\\", "/"), "rotulo": rotulo, "texto": texto,
                "emocao": emocao_esperada(texto) if texto else "neutra", "pontas": pontas, "entonacao": ent}
        n_pal = len(_palavras(texto))
        if n_pal and pontas.get("segundos_fala"):
            fala["ritmo"] = round(n_pal / pontas["segundos_fala"], 2)
        if ouvir and texto:
            ouvidas = ouvir(arq)
            txt = comparar_texto(texto, ouvidas)
            if ouvidas:
                txt["fim_palavra_colado"] = bool(pontas["duracao"] - ouvidas[-1][2] < 0.03)
            fala["texto_ouvido"] = txt
        falas.append(fala)
    f0s = [f["entonacao"]["f0_mediano"] for f in falas if f["entonacao"].get("f0_mediano")]
    vars_ = [f["entonacao"]["variacao_st"] for f in falas if f["entonacao"].get("f0_mediano")]
    ref = {"f0": float(np.median(f0s)) if f0s else None, "var": float(np.median(vars_)) if vars_ else None}
    for f in falas:
        f["graves"], f["avisos"] = avaliar(f, ref)
    resumo = {"falas": len(falas), "com_grave": sum(1 for f in falas if f["graves"]),
              "com_aviso": sum(1 for f in falas if f["avisos"] and not f["graves"]),
              "aprovada": not any(f["graves"] for f in falas)}
    return {"parte": os.path.basename(os.path.dirname(os.path.abspath(pasta))) + "/" + os.path.basename(os.path.abspath(pasta)),
            "resumo": resumo, "referencia": ref, "falas": falas}


def pagina_html(rel):
    """Página escura para ouvir cada fala com os avisos ao lado (abrir de dentro da pasta da parte)."""
    e = html.escape
    linhas = []
    for f in rel["falas"]:
        cls = "grave" if f["graves"] else "aviso" if f["avisos"] else "ok"
        selo = "PROBLEMA" if f["graves"] else "conferir" if f["avisos"] else "ok"
        itens = "".join(f"<li class=g>{e(x)}</li>" for x in f["graves"]) + "".join(f"<li>{e(x)}</li>" for x in f["avisos"])
        ent, p = f["entonacao"], f["pontas"]
        med = (f"variação {ent.get('variacao_st', '–')} st · fim {ent.get('final_st', '–')} st · "
               f"ritmo {f.get('ritmo', '–')} pal/s · respiro final {int(p.get('cauda', 0) * 1000)} ms")
        ouvido = f.get("texto_ouvido", {}).get("ouvido", "")
        linhas.append(f"""<article class="{cls}"><header><b>{e(f['rotulo'])}</b><span class="selo {cls}">{selo}</span>
<span class=emo>emoção esperada: {e(f['emocao'])}</span></header>
<audio controls preload=none src="{e(f['arquivo'])}"></audio>
<p class=texto>{e(f['texto']) or '<i>sem texto de referência</i>'}</p>
{f'<p class=ouvido>ouvido: {e(ouvido)}</p>' if ouvido else ''}
<ul>{itens or '<li class=okk>nada a apontar</li>'}</ul><p class=med>{e(med)}</p></article>""")
    r = rel["resumo"]
    return f"""<!DOCTYPE html><html lang=pt-BR><meta charset=utf-8><title>Revisão das narrações · {e(rel['parte'])}</title>
<style>body{{background:#0B0A12;color:#F5F3FF;font:14px/1.5 Inter,system-ui,sans-serif;max-width:900px;margin:24px auto;padding:0 16px}}
h1{{font-size:20px}}.res{{color:#C3BED7}}article{{border:1px solid #2A2440;border-radius:12px;background:#12101C;padding:12px 14px;margin:10px 0}}
article.grave{{border-color:#F87171}}article.aviso{{border-color:#a17c1c}}header{{display:flex;gap:10px;align-items:center;flex-wrap:wrap}}
.selo{{font-size:11px;padding:2px 8px;border-radius:99px;background:#171425}}.selo.grave{{color:#F87171}}.selo.aviso{{color:#FBBF24}}.selo.ok{{color:#34D399}}
.emo{{color:#8D86A8;font-size:12px}}audio{{width:100%;margin:8px 0;height:32px}}.texto{{margin:4px 0}}.ouvido{{color:#8D86A8;font-size:12px;margin:2px 0}}
ul{{margin:6px 0;padding-left:18px}}li{{color:#FDE68A}}li.g{{color:#FECACA;font-weight:600}}li.okk{{color:#34D399}}.med{{color:#625C7B;font-size:11px;margin:4px 0 0}}</style>
<h1>Revisão das narrações · {e(rel['parte'])}</h1>
<p class=res>{r['falas']} falas · <b style="color:#F87171">{r['com_grave']} com problema</b> · <b style="color:#FBBF24">{r['com_aviso']} para conferir</b> ·
{'APROVADA nos testes automáticos (a emoção ainda precisa do ouvido)' if r['aprovada'] else 'REPROVADA: refazer as falas com problema'}</p>
{''.join(linhas)}</html>"""


def salvar(pasta, rel):
    with open(os.path.join(pasta, "revisao_voz.json"), "w", encoding="utf-8") as fh:
        json.dump(rel, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(pasta, "revisao_voz.html"), "w", encoding="utf-8") as fh:
        fh.write(pagina_html(rel))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pasta", nargs="?", help="pasta da parte, ex.: filho-prodigo/p1")
    ap.add_argument("--todas", action="store_true", help="revisa todas as partes com voz/")
    ap.add_argument("--sem-whisper", action="store_true", help="só sinal (rápido), sem conferir palavras")
    a = ap.parse_args()
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if a.todas:
        pastas = sorted(os.path.dirname(v) for v in __import__("glob").glob(os.path.join(raiz, "*", "p*", "voz")))
    elif a.pasta:
        pastas = [a.pasta if os.path.isabs(a.pasta) else os.path.join(raiz, a.pasta)]
    else:
        ap.error("informe a pasta da parte ou --todas")
    reprovou = False
    for pasta in pastas:
        rel = revisar_parte(pasta, usar_whisper=not a.sem_whisper)
        if not rel["falas"]:
            continue
        salvar(pasta, rel)
        r = rel["resumo"]
        reprovou |= not r["aprovada"]
        print(f"{rel['parte']}: {r['falas']} falas · {r['com_grave']} com problema · {r['com_aviso']} para conferir"
              f" -> {os.path.join(pasta, 'revisao_voz.html')}")
        for f in rel["falas"]:
            for g in f["graves"]:
                print(f"   PROBLEMA {f['rotulo']}: {g}")
    sys.exit(1 if reprovou else 0)


if __name__ == "__main__":
    main()
