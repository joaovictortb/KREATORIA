"""Sons de ambiente por cena (vento, mar, grilos, lamparina, ovelhas...), embaixo da narração.

    python -m estudio.sons construir      # monta a biblioteca reencontro/sons/ (uma vez só)
    python -m estudio.sons ouvir <tag>    # toca no player padrão, para conferir

Biblioteca: cada tag vira um .wav 48 kHz estéreo, em loop sem emenda, já no volume do seu tipo.
- sintetizados aqui (sem licença a respeitar): vento, mar, lamparina, noite (vento noturno, sem grilo), casa;
- gravações do Wikimedia Commons (domínio público, CC0 ou CC BY): campo, ovelhas, cabras, fogo, chuva, vento_forte.
Escolha da cena: cenas_pN.json "som" ("noite+fogo", "" = sem som) ou, sem isso, palavras do prompt em inglês.
Uma cena tem até duas camadas: base (o lugar) + detalhe (bicho, fogo).
"""
import json, os, re, subprocess, sys

import numpy as np

SR = 48000
LOOP_S = 40
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # reencontro/
PASTA = os.path.join(RAIZ, "sons")
BRUTOS = r"D:\caches\sons_brutos"

# volume de cada tipo (LUFS do arquivo da biblioteca). A narração final fica em -15: o ambiente vem bem por baixo.
ALVO = {"vento": -27, "vento_forte": -27, "mar": -25, "chuva": -26, "noite": -29, "casa": -40, "campo": -28,
        "lamparina": -33, "ovelhas": -29, "cabras": -30, "fogo": -29}

BAIXADOS = {   # tag: (arquivo em BRUTOS, crédito obrigatório ou "")
    "campo": ("brisa_passaros.ogg", ""),                       # Gentle breeze and birds singing.ogg, domínio público
    "ovelhas": ("ovelhas_campo.ogg", ""),                      # Corner of a sheep field in summer.ogg, domínio público
    "cabras": ("cabras.ogg", ""),                              # Herd of goats bleating.ogg, domínio público
    "chuva": ("chuva_trovao.ogg", ""),                         # Rain and thunder (1).ogg, domínio público
    "vento_forte": ("vento_forte.ogg", ""),                    # Howling wind.ogg, CC0
    "fogo": ("fogueira.ogg", "Som de fogueira: Work With Sounds / Werstas (Wikimedia Commons), licença CC BY 4.0."),
}

# palavras do prompt (inglês) -> tag. A primeira que casar ganha.
BASE = [("mar", r"\b(sea|ocean|waves?|shore|boat|ship|sailors?|fishermen|fishing)\b"),
        ("chuva", r"\b(rain|raining|thunder|lightning|storm)\b"),
        ("casa", r"\b(inside|interior|indoors?|house|room|tent|palace|prison|cell|home|hall|temple)\b"),
        ("noite", r"\b(night|starry|stars|moon|moonlight)\b"),
        ("vento_forte", r"\b(sandstorm|howling|whirlwind|gale)\b"),
        ("campo", r"\b(field|barley|wheat|harvest|garden|meadow|olive|vineyard|grain|pasture|birds?|morning)\b")]
BASE_PADRAO = "vento"
DETALHE = [("ovelhas", r"\b(sheep|flocks?|lambs?|ewes?|shepherds?)\b"),
           ("cabras", r"\bgoats?\b"),
           ("lamparina", r"\b(oil lamp|lamps?|candles?)\b"),
           ("fogo", r"\b(fire|campfire|bonfire|torch\w*|flames?|burning)\b")]
GANHO_DETALHE = {"lamparina": 1.0, "fogo": 0.45, "ovelhas": 0.8, "cabras": 0.7}
RAMPA_S = 0.9   # troca suave entre ambientes de cenas seguidas


# ---------- síntese (ruído feito no domínio da frequência = loop perfeito por construção) ----------
def _ruido(n, rng, expoente, f_lo=20, f_hi=16000):
    """Ruído colorido circular: expoente 0 = branco, 1 = rosa, 2 = marrom; com banda passante suave."""
    esp = rng.normal(size=n // 2 + 1) + 1j * rng.normal(size=n // 2 + 1)
    f = np.fft.rfftfreq(n, 1 / SR); f[0] = 1
    esp *= f ** (-expoente / 2)
    esp *= 1 / (1 + (f_lo / f) ** 4) / (1 + (f / f_hi) ** 4)
    x = np.fft.irfft(esp, n)
    return x / (np.abs(x).max() + 1e-9)


def _envoltoria(n, rng, ciclos=(1, 2, 3, 5, 8)):
    """Curva lenta 0..1 periódica no loop (rajadas de vento, respiração do mar)."""
    t = np.arange(n) / n
    e = sum(rng.uniform(0.4, 1) / k ** 0.6 * np.cos(2 * np.pi * k * t + rng.uniform(0, 6.3)) for k in ciclos)
    return (e - e.min()) / (e.max() - e.min())


def _eventos(n, rng, por_segundo, forma):
    """Soma de eventos curtos em instantes aleatórios, com volta circular (estalos, ondas)."""
    x = np.zeros(n)
    for _ in range(rng.poisson(por_segundo * n / SR)):
        ev = forma(rng); i = rng.integers(n)
        idx = (i + np.arange(len(ev))) % n
        x[idx] += ev
    return x


def _estereo(f, rng, n):
    """Dois canais parecidos, mas não iguais (sensação de espaço)."""
    a, b = f(np.random.default_rng(rng.integers(1 << 30))), f(np.random.default_rng(rng.integers(1 << 30)))
    return np.stack([0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b], 1)


def sint_vento(rng, n):
    def canal(r):
        env = _envoltoria(n, r)
        corpo = _ruido(n, r, 2, 60, 1400) * (0.3 + 0.7 * env)
        sopro = _ruido(n, r, 1, 250, 2800) * (0.15 + 0.85 * env ** 2) * 0.45      # o "chhh" que faz parecer vento
        assobio = _ruido(n, r, 1, 450, 800) * _envoltoria(n, r, (2, 3, 7, 11)) ** 3 * 0.3
        return corpo + sopro + assobio
    return _estereo(canal, rng, n)


def sint_mar(rng, n):
    def onda(r):
        sobe, desce = int(r.uniform(1.8, 3.0) * SR), int(r.uniform(3, 5) * SR)
        return np.concatenate([np.sin(np.linspace(0, np.pi / 2, sobe)) ** 2, np.exp(-np.linspace(0, 5, desce))]) * r.uniform(0.6, 1)
    def canal(r):
        env = np.clip(_eventos(n, r, 1 / 8, onda), 0, 1.3)
        espuma = _ruido(n, r, 1, 400, 7000)
        return _ruido(n, r, 2, 30, 700) * (0.35 + 0.65 * env) + espuma * (0.12 + env ** 2 * 0.7)
    return _estereo(canal, rng, n)


def sint_lamparina(rng, n):
    def estalo(r):
        d = int(r.uniform(0.004, 0.03) * SR)
        return r.normal(size=d) * np.exp(-np.linspace(0, 6, d)) * r.uniform(0.1, 1) ** 3
    def canal(r):
        chama = _ruido(n, r, 2, 40, 500) * (0.5 + 0.5 * _envoltoria(n, r, (7, 13, 29, 41))) * 0.25
        estalos = _eventos(n, r, 4, estalo)
        f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1)
        estalos = np.fft.irfft(np.fft.rfft(estalos) / (1 + (800 / f) ** 2) / (1 + (f / 4500) ** 4), n)   # estalo abafado, sem "clique"
        return chama + estalos * 0.5
    return _estereo(canal, rng, n)


def sint_noite(rng, n):
    """Noite calma: vento baixo e abafado, sem bichos (João não gostou do grilo sintético em 10/12)."""
    x = sint_vento(rng, n)
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1)[:, None]
    return np.fft.irfft(np.fft.rfft(x, axis=0) / (1 + (f / 700) ** 4), n, axis=0)   # tira o agudo: mais quieto, de noite


def sint_casa(rng, n):
    return _estereo(lambda r: _ruido(n, r, 2, 30, 260) + _ruido(n, r, 0, 2000, 9000) * 0.02, rng, n)


SINTETICOS = {"vento": sint_vento, "mar": sint_mar, "lamparina": sint_lamparina, "noite": sint_noite, "casa": sint_casa}


# ---------- biblioteca ----------
def _ler(arq):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", arq, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def _gravar(arq, x):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", arq],
                   input=np.clip(x, -1, 1).astype(np.float32).tobytes(), check=True)


def _lufs(arq):
    log = subprocess.run(["ffmpeg", "-v", "info", "-i", arq, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])


def _emendar(x, cruz_s=1.5):
    """Loop sem emenda: o fim entra suave por cima do começo."""
    c = int(cruz_s * SR)
    y = x[:-c].copy(); r = np.linspace(0, 1, c)[:, None]
    y[:c] = x[:c] * r + x[-c:] * (1 - r)
    return y


def construir():
    os.makedirs(PASTA, exist_ok=True)
    rng = np.random.default_rng(7)
    creditos = {}
    for tag in ALVO:
        if tag in SINTETICOS:
            x = SINTETICOS[tag](rng, SR * LOOP_S)
        else:
            arq, cred = BAIXADOS[tag]
            x = _emendar(_ler(os.path.join(BRUTOS, arq)))
            if cred:
                creditos[tag] = cred
        x = x / (np.abs(x).max() + 1e-9) * 0.5
        saida = os.path.join(PASTA, tag + ".wav")
        _gravar(saida, x)
        ganho = 10 ** ((ALVO[tag] - _lufs(saida)) / 20)
        _gravar(saida, x * ganho)
        print(f"{tag:12} {len(x) / SR:5.1f} s  {_lufs(saida):6.1f} LUFS", flush=True)
    json.dump(creditos, open(os.path.join(PASTA, "creditos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------- escolha e trilha ----------
def escolher(cena):
    """[base, detalhe?] de uma cena: "som" explícito no cenas_pN.json ou palavras do prompt."""
    if "som" in cena:
        return [t for t in cena["som"].split("+") if t.strip()]
    p = cena.get("prompt", "").lower()
    base = next((t for t, rx in BASE if re.search(rx, p)), BASE_PADRAO)
    detalhe = next((t for t, rx in DETALHE if re.search(rx, p)), None)
    if detalhe == "lamparina" and base not in ("casa", "noite"):
        detalhe = None   # lamparina só dentro de casa ou à noite
    return [base] + ([detalhe] if detalhe else [])


def trilha(cenas, planos, fim, saida):
    """Grava a faixa de ambiente do vídeo. planos: [{"img": "cenaNN_v", "s", "e"}]. Devolve os créditos usados."""
    n = int(fim * SR)
    camadas = {}
    for pl in planos:
        num = int(re.search(r"cena(\d+)", pl["img"]).group(1))
        for i, tag in enumerate(escolher(cenas.get(num, {}))):
            g = camadas.setdefault(tag, np.zeros(n))
            g[int(pl["s"] * SR):int(pl["e"] * SR)] = 1.0 if i == 0 else GANHO_DETALHE.get(tag, 0.6)
    rampa = np.hanning(int(RAMPA_S * SR)); rampa /= rampa.sum()
    mix = np.zeros((n, 2))
    for tag, g in camadas.items():
        arq = os.path.join(PASTA, tag + ".wav")
        if not os.path.exists(arq):
            raise FileNotFoundError(f"som '{tag}' não existe na biblioteca; rode: python -m estudio.sons construir")
        loop = _ler(arq)
        sinal = np.tile(loop, (n // len(loop) + 1, 1))[:n]
        mix += sinal * np.convolve(g, rampa, "same")[:, None]
    f = int(2 * SR); mix[-f:] *= np.linspace(1, 0, f)[:, None]
    _gravar(saida, mix)
    cred = json.load(open(os.path.join(PASTA, "creditos.json"), encoding="utf-8"))
    return sorted({cred[t] for t in camadas if t in cred})


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "construir":
        construir()
    elif len(sys.argv) > 2 and sys.argv[1] == "ouvir":
        os.startfile(os.path.join(PASTA, sys.argv[2] + ".wav"))
    else:
        print(__doc__)
