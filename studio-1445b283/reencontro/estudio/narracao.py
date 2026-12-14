"""Etapa NARRAÇÃO: Voice Studio (VoxCPM2) + conferência com Whisper + tempo de cada palavra.
Uso: python -m estudio.narracao <serie> <parte> [--voz arquivo.json]

- Voz: vozes/<serie.voz> (ou --voz). Campos: engine, seed, speed, ref_audio + ref_text_arquivo (clone) e/ou instruct.
- Cada fala é conferida pelo Whisper: abaixo de 90% tenta outras seeds; abaixo de 80% no fim, a etapa FALHA.
- Saídas: pN/voz/cenaXX.wav, pN/voz/cartao.wav, pN/tempos.json. Registro: refaz só a fala cujo texto ou voz mudou.
"""
import argparse, difflib, hashlib, json, os, re, subprocess, time

import requests

from . import alinhar
from .gpu import trava_gpu
from . import servidor_voz
from .servidor_voz import voz_ligada
from .serie import Serie, VOZES

API = "http://127.0.0.1:3900"
NOTA_BOA, NOTA_MINIMA = 0.90, 0.80
VOLUME_FALA = -20.0   # LUFS de cada fala: todas no mesmo volume, sem uma "pular" mais alta que a outra
# mesmo acabamento em toda fala: corpo nos graves, menos aspereza nos agudos, compressão suave
# Fade curtinho nas pontas de cada fala: emenda entre blocos sem estalo (não come consoante).
PISO_CORTE_DB = -42   # respirar() só abre pausa onde o som está abaixo disto (senão corta voz)
EMENDA_S = 0.012      # suavização de cada lado da pausa inserida
PONTAS = "afade=t=in:d=0.015,areverse,afade=t=in:d=0.04,areverse"
TIMBRE = "highpass=f=60,bass=g=2.5:f=130,equalizer=f=3500:t=q:w=1.2:g=-2,acompressor=threshold=-24dB:ratio=2.5:attack=15:release=250"


def volume_integrado(caminho):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", caminho, "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    achados = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    return float(achados[-1]) if achados else VOLUME_FALA


# Nomes bíblicos que o TTS lê errado: grafia do roteiro -> grafia que soa certa em português.
PRONUNCIA = {
    "Moabe": "Moábi",
    "Boaz": "Bôaz",
    "Booz": "Bôaz",
    "Jessé": "Jessê",
    "Haman": "Amã",     # o TTS lia o H como R ("Raman"); em português o H é mudo (12/12)
    "Hamã": "Amã",
    "Hegai": "Egái",    # idem ("Regai")
}


def para_falar(frase):
    """Texto enviado ao TTS: sem aspas; SENHOR em caixa alta vira Senhor (senão pode soletrar);
    nomes de PRONUNCIA trocados pela grafia que soa certa."""
    texto = re.sub(r"[\"“”']", "", frase).replace("SENHOR", "Senhor").strip()
    for grafia, soa in PRONUNCIA.items():
        texto = re.sub(rf"\b{grafia}\b", soa, texto)
    return texto


class Narrador:
    def __init__(self, arq_voz):
        self.cfg = json.load(open(os.path.join(VOZES, arq_voz), encoding="utf-8"))
        self.ref = os.path.join(VOZES, self.cfg["ref_audio"]) if self.cfg.get("ref_audio") else None
        self.ref_txt = open(os.path.join(VOZES, self.cfg["ref_text_arquivo"]), encoding="utf-8").read().strip() if self.ref else ""
        self.id = hashlib.sha1(json.dumps(self.cfg, sort_keys=True).encode()).hexdigest()[:8]

    TENTATIVAS_VOZ = 3

    def _post_com_retomada(self, data):
        """POST /generate; se o Voice Studio travar (503 "abandoned", timeout, conexão caída), reinicia e tenta de novo.
        Motivo (11/12): duas sessões usando o mesmo Voice Studio esgotaram a VRAM e o job ficou preso para sempre."""
        erro = None
        for tentativa in range(1, self.TENTATIVAS_VOZ + 1):
            try:
                if self.ref:
                    with open(self.ref, "rb") as fh:
                        r = requests.post(f"{API}/generate", timeout=600, data={**data, "ref_text": self.ref_txt},
                                          files={"ref_audio": ("ref.wav", fh, "audio/wav")})
                else:
                    r = requests.post(f"{API}/generate", timeout=600, data=data)
                if r.status_code == 200 and r.headers.get("content-type", "").startswith("audio"):
                    return r
                erro = f"Voice Studio respondeu {r.status_code}: {r.text[:200]}"
                if r.status_code < 500:
                    raise RuntimeError(erro)   # pedido ruim: repetir não resolve
            except requests.RequestException as e:
                erro = f"Voice Studio sem resposta: {e}"
            print(f"[voz] falha {tentativa}/{self.TENTATIVAS_VOZ}: {erro[:160]}", flush=True)
            if tentativa < self.TENTATIVAS_VOZ:
                servidor_voz.reiniciar()
        raise RuntimeError(erro)

    def sintetizar(self, texto, destino, seed):
        # effect_preset "raw": sem o corte de pontas do Voice Studio (preset "broadcast" apara a cauda pelo piso de fala
        # e cortava a última sílaba, 12/12) nem a masterização dele; pontas, timbre e volume ficam no ffmpeg abaixo.
        data = {"text": texto, "language": "pt", "engine": self.cfg["engine"], "seed": str(seed),
                "trim_engine_silence": "false", "effect_preset": "raw"}
        for campo in ("speed", "instruct"):
            if self.cfg.get(campo):
                data[campo] = str(self.cfg[campo])
        r = self._post_com_retomada(data)
        bruto = destino + ".bruto.wav"
        open(bruto, "wb").write(r.content)
        # 44,1 kHz mono, sem silêncio sobrando nas pontas (a montagem controla as pausas).
        # start_silence guarda o ataque (60 ms) e o decaimento da última sílaba (200 ms): cortar seco em -45 dB
        # deixava a voz sumindo ainda a -9 dB do normal ("voz cortada no final"; ver estudio/revisao_voz.py).
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", bruto, "-af",
                        "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.06,areverse,"
                        "silenceremove=start_periods=1:start_threshold=-60dB:start_silence=0.2,areverse,apad=pad_dur=0.05,"
                        + TIMBRE + "," + PONTAS,
                        "-ac", "1", "-ar", "44100", destino + ".tmp.wav"], check=True)
        ganho = VOLUME_FALA - volume_integrado(destino + ".tmp.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", destino + ".tmp.wav", "-af", f"volume={ganho:.2f}dB,alimiter=limit=0.95",
                        "-ac", "1", "-ar", "44100", destino], check=True)
        os.remove(bruto); os.remove(destino + ".tmp.wav")
        suavizar_fim(destino)

    @staticmethod
    def conferir(caminho, texto):
        norm = lambda t: [alinhar._norm(w) for w in t.split() if alinhar._norm(w)]
        ouvido = " ".join(w for w, _, _ in alinhar.ouvir(caminho))
        return difflib.SequenceMatcher(None, norm(texto), norm(ouvido)).ratio()

    def gerar(self, texto, destino, rotulo):
        if self.cfg.get("f0_alvo"):
            return self.gerar_no_tom(texto, destino, rotulo)
        seeds = [self.cfg.get("seed", 7), 11, 23, 41]
        melhor = (-1, None)
        for i, seed in enumerate(seeds, 1):
            t0 = time.time()
            self.sintetizar(texto, destino, seed)
            nota = self.conferir(destino, texto)
            print(f"{rotulo}: tentativa {i}, Whisper confere {nota:.0%} ({round(time.time() - t0)} s)", flush=True)
            if nota > melhor[0]:
                melhor = (nota, seed)
            if nota >= NOTA_BOA:
                return nota
        if melhor[1] != seeds[-1]:
            self.sintetizar(texto, destino, melhor[1])
        if melhor[0] < NOTA_MINIMA:
            raise RuntimeError(f"{rotulo}: narração reprovada ({melhor[0]:.0%} no Whisper). Revisar o texto ou a voz.")
        print(f"AVISO {rotulo}: melhor conferência {melhor[0]:.0%}, ouvir antes de publicar", flush=True)
        return melhor[0]


def f0_mediano(caminho):
    """Altura mediana da voz (Hz) por autocorrelação em janelas de 40 ms com voz."""
    import numpy as np
    y = alinhar.audio_16k(caminho); sr = 16000; jan = 640
    lo, hi = sr // 250, sr // 60
    alturas = []
    for i in range(0, len(y) - jan, jan // 2):
        q = y[i:i + jan] - y[i:i + jan].mean()
        if np.sqrt(np.mean(q * q)) < 0.02:
            continue
        ac = np.correlate(q, q, "full")[jan - 1:]
        k = lo + int(np.argmax(ac[lo:hi]))
        if ac[k] > 0.3 * ac[0]:
            alturas.append(sr / k)
    return float(np.median(alturas)) if alturas else 0.0


def suavizar_fim(caminho, fade_s=0.15, piso_db=-60.0):
    """O VoxCPM2 termina a última sílaba rápido (cai ~20 dB e some, 12/12): soa como voz cortada.
    Descida em cosseno nos fade_s finais do som (até o último trecho de 10 ms acima de piso_db),
    emendando no silêncio. Não mexe no começo nem no meio."""
    import wave
    import numpy as np
    with wave.open(caminho) as wf:
        sr, nc, sw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth()
        x = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).reshape(-1, nc).astype(float)
    q = int(0.01 * sr)
    if sw != 2 or len(x) < q * 20:
        return
    mono = x.mean(1)
    db = np.array([20 * np.log10(np.sqrt(np.mean((mono[i:i + q] / 32768) ** 2)) + 1e-9) for i in range(0, len(mono) - q + 1, q)])
    som = np.nonzero(db > piso_db)[0]
    if not len(som):
        return
    fim = (som[-1] + 1) * q
    ini = max(0, fim - int(fade_s * sr))
    x[ini:fim] *= (0.5 * (1 + np.cos(np.linspace(0, np.pi, fim - ini))))[:, None]
    with wave.open(caminho, "wb") as wf:
        wf.setnchannels(nc); wf.setsampwidth(sw); wf.setframerate(sr)
        wf.writeframes(np.clip(x, -32768, 32767).astype(np.int16).tobytes())


def respirar(caminho, palavras, pausa_frase=0.45, pausa_virgula=0.15):
    """Ritmo calmo sem esticar a voz: insere silêncio no respiro depois de ponto (pausa_frase)
    e de vírgula (pausa_virgula), cortando no ponto de menor energia entre as duas palavras.
    Reescreve o wav e devolve as palavras com os tempos deslocados."""
    import wave
    import numpy as np
    with wave.open(caminho) as wf:
        sr, nc, sw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth()
        x = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).reshape(-1, nc)
    cortes = []   # (amostra, segundos de silêncio)
    for a, b in zip(palavras, palavras[1:]):
        extra = pausa_frase if re.search(r"[.!?]$", a["w"]) else pausa_virgula if re.search(r"[,;:]$", a["w"]) else 0
        if not extra:
            continue
        i0, i1 = int((a["t"] + a["d"] - 0.05) * sr), int((b["t"] + 0.03) * sr)
        if i1 - i0 < int(0.01 * sr):
            i0, i1 = int((a["t"] + a["d"]) * sr) - int(0.06 * sr), int((a["t"] + a["d"]) * sr) + int(0.06 * sr)
        i0, i1 = max(i0, 0), min(i1, len(x))
        if i1 <= i0:
            continue
        w = int(0.01 * sr)
        passo = max(1, w // 2)
        ener = [np.sqrt(np.mean(x[k:k + w].astype(float) ** 2)) for k in range(i0, max(i0 + 1, i1 - w), passo)]
        if 20 * np.log10(min(ener) / 32768 + 1e-9) > PISO_CORTE_DB:
            continue   # sem silêncio entre as palavras: cortar ali quebra a fala (estalo, palavra picada; 12/12)
        cortes.append((i0 + int(np.argmin(ener)) * passo + w // 2, extra))
    pedacos, ini, desl, novos = [], 0, 0.0, []
    mapa = []   # (tempo original do corte, deslocamento acumulado depois dele)
    f = int(EMENDA_S * sr)
    descida = (0.5 * (1 + np.cos(np.linspace(0, np.pi, f))))[:, None]
    y = x.astype(float)
    for c, extra in cortes:   # emenda suave dos dois lados: sem degrau de amplitude, sem estalo
        a, b = max(ini, c - f), min(len(y), c + f)
        y[a:c] *= descida[f - (c - a):]
        y[c:b] *= descida[::-1][:b - c]
    for c, extra in cortes:
        pedacos += [y[ini:c], np.zeros((int(extra * sr), nc))]
        ini = c; desl += extra; mapa.append((c / sr, desl))
    pedacos.append(y[ini:])
    with wave.open(caminho, "wb") as wf:
        wf.setnchannels(nc); wf.setsampwidth(sw); wf.setframerate(sr)
        wf.writeframes(np.clip(np.concatenate(pedacos), -32768, 32767).astype(np.int16).tobytes())
    for p in palavras:
        d = 0.0
        for t, acum in mapa:
            if p["t"] >= t:
                d = acum
        novos.append({**p, "t": round(p["t"] + d, 3)})
    return novos


def estatica_nas_pontas(caminho, janela=0.15):
    """True se a fala começa/termina com ruído chapado (tipo TV fora do ar) em vez de voz.
    Causa típica: referência do clone cortada no meio de um som; o modelo "continua" esse pedaço.
    Mede planicidade espectral (voz ~0,02-0,08; estática >0,2) nos quadros de 20 ms com som."""
    import wave
    import numpy as np
    with wave.open(caminho) as wf:
        sr, nc = wf.getframerate(), wf.getnchannels()
        x = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(float) / 32768
    x = x.reshape(-1, nc).mean(1); w = int(0.02 * sr); n = int(janela * sr)

    def ruidosos(seg):
        cont = 0
        for k in range(0, len(seg) - w + 1, w):
            q = seg[k:k + w]
            if 20 * np.log10(np.sqrt((q * q).mean()) + 1e-9) < -32:
                continue
            f = np.abs(np.fft.rfft(q * np.hanning(w))) + 1e-12
            fr = np.fft.rfftfreq(w, 1 / sr)
            # chiado de banda larga: plano E com energia grave (o "s" de fim de palavra é só agudo)
            if np.exp(np.log(f).mean()) / f.mean() > 0.2 and (f[fr < 2000] ** 2).sum() / (f ** 2).sum() > 0.1:
                cont += 1
        return cont

    return ruidosos(x[:n]) >= 3 or ruidosos(x[-n:]) >= 3


def _gerar_no_tom(self, texto, destino, rotulo):
    """Tenta até 8 sementes; fica com a que passa no Whisper e tem o tom mais perto do alvo.
    Mantém todas as falas na mesma altura de voz (sem "um bloco grave, outro agudo")."""
    alvo, tol = self.cfg["f0_alvo"], self.cfg.get("f0_tolerancia", 10)
    melhor = None   # (erro_tom, -nota, seed)
    for i, seed in enumerate([self.cfg.get("seed", 7), 11, 23, 41, 59, 73, 89, 97], 1):
        t0 = time.time()
        self.sintetizar(texto, destino, seed)
        nota, f0 = self.conferir(destino, texto), f0_mediano(destino)
        print(f"{rotulo}: tentativa {i}, Whisper {nota:.0%}, tom {f0:.0f} Hz (alvo {alvo}) ({round(time.time() - t0)} s)", flush=True)
        if estatica_nas_pontas(destino):
            print(f"{rotulo}: tentativa {i} descartada, chiado na ponta da fala", flush=True)
            continue
        if nota >= NOTA_MINIMA:
            cand = (abs(f0 - alvo), -nota, seed)
            melhor = min(melhor, cand) if melhor else cand
            if nota >= 0.85 and abs(f0 - alvo) <= tol:   # no tom e bem conferida: para de tentar (cada tentativa ~40 s)
                return nota
    if not melhor:
        raise RuntimeError(f"{rotulo}: nenhuma tentativa passou no Whisper ({NOTA_MINIMA:.0%}).")
    self.sintetizar(texto, destino, melhor[2])
    print(f"AVISO {rotulo}: tom fora da faixa em todas; usando {melhor[0]:.0f} Hz de diferença, ouvir antes de publicar", flush=True)
    return -melhor[1]


Narrador.gerar_no_tom = _gerar_no_tom


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("serie"); ap.add_argument("parte", type=int); ap.add_argument("--voz")
    a = ap.parse_args()
    s = Serie.abrir(a.serie); P = s.parte(a.parte)
    pasta = os.path.join(P, "voz"); os.makedirs(pasta, exist_ok=True)
    nar = Narrador(a.voz or s.voz)
    if s.ritmo.get("velocidade"):   # ritmo calmo por série; muda o id da voz, então refaz as falas
        nar.cfg["speed"] = s.ritmo["velocidade"]
        nar.id = hashlib.sha1(json.dumps(nar.cfg, sort_keys=True).encode()).hexdigest()[:8]
    arq_reg, arq_tempos = os.path.join(pasta, "registro.json"), os.path.join(P, "tempos.json")
    reg = json.load(open(arq_reg, encoding="utf-8")) if os.path.exists(arq_reg) else {}
    tempos = {t["n"]: t for t in json.load(open(arq_tempos, encoding="utf-8"))} if os.path.exists(arq_tempos) else {}
    if s.formato == "jose":   # um áudio por bloco de frases (fala corrida, tom coeso); placa final sem fala
        arq_tempos = os.path.join(P, "tempos_blocos.json")
        tempos = {t["b"]: t for t in json.load(open(arq_tempos, encoding="utf-8"))} if os.path.exists(arq_tempos) else {}
        falas = [(f"bloco{b['b']:02d}", b["texto"], b) for b in s.blocos(a.parte)]
    else:
        falas = [(f"cena{c['n']:02d}", c["frase"], c["n"]) for c in s.roteiro(a.parte)] + [("cartao", s.cartao_fala(a.parte), None)]
    vozes = {}   # novela: bloco com "voz" própria (personagem) usa outro Narrador
    def voz_de(n):
        arq = n.get("voz") if isinstance(n, dict) else None
        if not arq:
            return nar
        if arq not in vozes:
            vozes[arq] = Narrador(arq)
        return vozes[arq]
    fila = [(nome, frase, n) for nome, frase, n in falas
            if reg.get(nome) != f"{voz_de(n).id}:{hashlib.sha1(frase.encode()).hexdigest()[:8]}"
            or not os.path.exists(os.path.join(pasta, nome + ".wav"))]
    if not fila:
        print("narração: nada a fazer", flush=True); return
    # o Voice Studio usa a placa: segura a trava (sem descarregar a voz) para nenhum gerador de imagem entrar junto
    with trava_gpu(f"narração {s.slug} p{a.parte}", vram_mb=3000, ram_gb=4.0, liberar_voz=False), voz_ligada():
        try:
            for i, (nome, frase, n) in enumerate(fila, 1):
                destino = os.path.join(pasta, nome + ".wav")
                voz_de(n).gerar(para_falar(frase), destino, f"fala {i} de {len(fila)} ({nome})")
                if isinstance(n, dict):
                    palavras = alinhar.alinhar(destino, frase)
                    if s.ritmo.get("pausa_frase") or s.ritmo.get("pausa_virgula"):
                        palavras = respirar(destino, palavras, s.ritmo.get("pausa_frase", 0), s.ritmo.get("pausa_virgula", 0))
                    tempos[n["b"]] = {**n, "wav": destino, "palavras": palavras}
                elif n is not None:
                    tempos[n] = {"n": n, "frase": frase, "palavras": alinhar.alinhar(destino, frase)}
                if n is not None:
                    with open(arq_tempos, "w", encoding="utf-8") as fh:
                        json.dump([tempos[k] for k in sorted(tempos)], fh, ensure_ascii=False, indent=1)
                reg[nome] = f"{voz_de(n).id}:{hashlib.sha1(frase.encode()).hexdigest()[:8]}"
                json.dump(reg, open(arq_reg, "w", encoding="utf-8"), indent=1)
        finally:
            requests.post(f"{API}/model/unload/engine:{nar.cfg['engine']}", timeout=60)   # devolve a placa


if __name__ == "__main__":
    main()
