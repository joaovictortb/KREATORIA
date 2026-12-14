# -*- coding: utf-8 -*-
"""Tempo real de cada palavra da narração, medido no áudio com faster-whisper (local, sem internet).

Substitui a estimativa antiga (tempo proporcional ao número de letras), que deixava a
legenda fora de sincronia. As palavras exibidas continuam sendo as do roteiro; o Whisper
só fornece QUANDO cada uma é dita. Palavras que o Whisper ouviu diferente recebem o tempo
interpolado entre as vizinhas reconhecidas.

Uso como módulo:  alinhar(caminho_audio, frase) -> [{"w", "t", "d"}]  (segundos, relativos ao início do arquivo)
Uso direto:       python alinhar.py arquivo.wav "frase do roteiro"
"""
import difflib, os, re, sys, unicodedata

os.environ["HF_HUB_OFFLINE"] = "1"
for _k, _v in (("HF_HOME", r"D:\caches\hf"), ("HF_HUB_CACHE", r"D:\caches\hf\hub")):
    os.environ[_k] = os.environ.get(_k, _v).strip('"')  # variáveis antigas do Windows vinham com aspas
_modelo = None


def _norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def _whisper():
    global _modelo
    if _modelo is None:
        from faster_whisper import WhisperModel
        _modelo = WhisperModel("small", device="cpu", compute_type="int8")
    return _modelo


def audio_16k(caminho):
    """Áudio mono 16 kHz em float32 decodificado pelo ffmpeg (o av instalado é incompatível com o faster-whisper)."""
    import subprocess
    import numpy as np
    bruto = subprocess.run(["ffmpeg", "-v", "error", "-i", str(caminho), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
    return np.frombuffer(bruto, dtype=np.float32).copy()


def ouvir(caminho):
    """Palavras reconhecidas com início e fim: [(texto, ini, fim)]."""
    segs, _ = _whisper().transcribe(audio_16k(caminho), language="pt", word_timestamps=True, vad_filter=False, beam_size=5)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in (s.words or [])]


def casar(roteiro, ouvidas, duracao):
    """Dá a cada palavra do roteiro um início e uma duração, usando as palavras ouvidas."""
    a = [_norm(w) for w in roteiro]
    b = [_norm(w) for w, _, _ in ouvidas]
    ini = [None] * len(roteiro)
    fim = [None] * len(roteiro)
    for bloco in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(bloco.size):
            _, s, e = ouvidas[bloco.b + k]
            ini[bloco.a + k], fim[bloco.a + k] = s, e
    # palavras não reconhecidas: interpolar entre as vizinhas conhecidas
    conhecidos = [i for i, x in enumerate(ini) if x is not None]
    if not conhecidos:  # nada reconhecido: divide por igual (melhor que nada, e avisa)
        print("AVISO: Whisper não reconheceu a frase; tempos divididos por igual", file=sys.stderr)
        passo = duracao / max(1, len(roteiro))
        return [{"w": w, "t": round(i * passo, 3), "d": round(passo, 3)} for i, w in enumerate(roteiro)]
    i = 0
    while i < len(roteiro):
        if ini[i] is not None:
            i += 1
            continue
        j = i
        while j < len(roteiro) and ini[j] is None:
            j += 1
        t0 = fim[i - 1] if i > 0 else 0.0
        t1 = ini[j] if j < len(roteiro) else duracao
        passo = max(0.0, t1 - t0) / (j - i)
        for k in range(i, j):
            ini[k], fim[k] = t0 + passo * (k - i), t0 + passo * (k - i + 1)
        i = j
    saida = []
    for k, w in enumerate(roteiro):
        t = max(0.0, ini[k])
        nxt = ini[k + 1] if k + 1 < len(roteiro) else max(fim[k], t)
        saida.append({"w": w, "t": round(t, 3), "d": round(max(0.05, nxt - t), 3)})
    return saida


def alinhar(caminho, frase, duracao=None):
    if duracao is None:
        import subprocess
        duracao = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                        "-of", "csv=p=0", str(caminho)], capture_output=True, text=True, check=True).stdout)
    return casar(frase.split(), ouvir(caminho), duracao)


if __name__ == "__main__":
    for x in alinhar(sys.argv[1], sys.argv[2]):
        print(f'{x["t"]:6.2f}  {x["d"]:5.2f}  {x["w"]}')
