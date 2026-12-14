"""Configuração de uma série (pasta reencontro/<serie>/):
    serie.json            {"slug", "titulo", "livro", "abrev", "total", "voz", "musica", "credito_musica"}
    roteiro/parteN.md     tabela | nº | frase | ref | desc | pers |   (parte 0 = protótipo)
    cenas_pN.json         {"cenas": {"1": {"prompt", "ip", "neg"?, "seed"?, "anima"?}}, "gancho"?, "comenta"?}
    pN/                   saídas da parte (img, clips, voz, seg, vídeos, estado.json)
"""
import json, os, re
from dataclasses import dataclass, field

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # reencontro/
VOZES = os.path.join(RAIZ, "vozes")


@dataclass
class Serie:
    pasta: str
    slug: str
    titulo: str
    livro: str
    abrev: str
    total: int
    voz: str
    musica: str
    credito_musica: str
    modelo_imagem: str = "sdxl_base"
    candidatos: int = 3
    formato: str = "padrao"   # "padrao": montagem.py | "jose": render_jose.py (formato do José do Egito aprovado)
    # ritmo calmo (opcional): {"velocidade": 0.9, "pausa_frase": 0.45, "pausa_virgula": 0.15, "gap": 1.0}
    ritmo: dict = field(default_factory=dict)
    nitidez: bool = False     # passada de nitidez nas imagens escolhidas (imagens.refinar)
    ambiente: bool = False    # sons de ambiente por cena embaixo da narração (estudio/sons.py), formato José
    personagens: dict = field(default_factory=dict)   # LoRA de rosto por personagem (estudio/personagem.py)
    camera: str = "profundidade"   # imagem parada no formato José: "profundidade" (paralaxe) | "pan" (câmera na horizontal)

    @classmethod
    def abrir(cls, nome_ou_pasta):
        pasta = nome_ou_pasta if os.path.isabs(nome_ou_pasta) else os.path.join(RAIZ, nome_ou_pasta)
        cfg = json.load(open(os.path.join(pasta, "serie.json"), encoding="utf-8"))
        return cls(pasta=pasta, **{k: cfg[k] for k in cls.__dataclass_fields__ if k in cfg})

    def parte(self, n):
        p = os.path.join(self.pasta, f"p{n}")
        os.makedirs(p, exist_ok=True)
        return p

    def roteiro(self, n):
        cenas = []
        with open(os.path.join(self.pasta, "roteiro", f"parte{n}.md"), encoding="utf-8") as fh:
            linhas = fh.readlines()
        for line in linhas:
            if not line.startswith("|") or re.match(r"^\|\s*-", line) or "nº" in line:
                continue
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if len(c) >= 5 and c[0].isdigit():
                cenas.append({"n": int(c[0]), "frase": c[1], "ref": c[2], "desc": c[3], "pers": c[4]})
        if not cenas:
            raise ValueError(f"roteiro/parte{n}.md sem cenas")
        return cenas

    def cenas(self, n):
        return {int(k): v for k, v in json.load(open(os.path.join(self.pasta, f"cenas_p{n}.json"), encoding="utf-8"))["cenas"].items()}

    def _cfg_cenas(self, n):
        return json.load(open(os.path.join(self.pasta, f"cenas_p{n}.json"), encoding="utf-8"))

    def blocos(self, n):
        """Blocos de narração (formato José): cada bloco é um áudio só, com várias cenas.
        cenas_pN.json: "blocos": [{"cenas": [1, 2, 3], "titulo": "..."}]. Sem isso: um bloco por cena.
        Fala de personagem (novela): {"cenas": [10], "voz": "voz_elenco_mulher_jovem.json", "quem": "RUTE"}."""
        rot = {c["n"]: c for c in self.roteiro(n)}
        definidos = self._cfg_cenas(n).get("blocos") or [{"cenas": [k], "titulo": ""} for k in sorted(rot)]
        saida = []
        for i, b in enumerate(definidos, 1):
            cenas = [rot[k] for k in b["cenas"]]
            saida.append({"b": i, "cenas": [c["n"] for c in cenas], "titulo": b.get("titulo", ""),
                          "texto": " ".join(c["frase"] for c in cenas), "frases": [c["frase"] for c in cenas],
                          "ref": self.juntar_refs([c["ref"] for c in cenas]),
                          **{k: b[k] for k in ("voz", "quem") if b.get(k)}})
        return saida

    def final(self, n):
        """Texto da placa final (formato José): [chamada, linha de baixo]."""
        padrao = ["Manda para quem precisa ouvir isso hoje.", f"Continua na Parte {n + 1}" if n < self.total else self.faixa(n)]
        return self._cfg_cenas(n).get("final", padrao)

    def gancho(self, n):
        """Frase grande do primeiro quadro (formato José), ex.: "E se Deus te pedisse para ir embora AGORA?".
        cenas_pN.json: "gancho". Palavra toda em MAIÚSCULA sai em dourado. Vazio = título normal do bloco 1."""
        return self._cfg_cenas(n).get("gancho", "").strip()

    def comenta(self, n):
        """Palavra do pedido de comentário na placa final ("Comenta AMÉM"). cenas_pN.json: "comenta"; "" desliga."""
        return self._cfg_cenas(n).get("comenta", "AMÉM").strip()

    def juntar_refs(self, refs):
        """['Rt 2:4', 'Rt 2:5'] -> 'Rute 2:4-5' (mesmo capítulo); senão a primeira."""
        partes = [r[len(self.abrev) + 1:] for r in refs if r.startswith(self.abrev + " ") and ":" in r]
        if not partes:
            return refs[0] if refs else self.livro
        cap = partes[0].split(":")[0]
        if any(p.split(":")[0] != cap for p in partes):   # atravessa capítulos: 'Rute 1:22–2:3'
            return f"{self.livro} {partes[0].split('-')[0]}–{partes[-1].split(':')[0]}:{partes[-1].split(':')[1].split('-')[-1]}"
        ini = partes[0].split(":")[1].split("-")[0]
        fim = partes[-1].split(":")[1].split("-")[-1]
        return f"{self.livro} {cap}:{ini}" + (f"-{fim}" if fim != ini else "")

    def ref_extenso(self, ref):
        """'Êx 14:21' -> 'Êxodo 14:21'."""
        return self.livro + ref[len(self.abrev):] if ref.startswith(self.abrev + " ") else ref

    def faixa(self, n):
        """Referência da parte inteira, ex.: 'Êxodo 14:21-22'."""
        refs = [c["ref"][len(self.abrev) + 1:] for c in self.roteiro(n) if c["ref"].startswith(self.abrev + " ")]
        cap, ini = refs[0].split(":")[0], refs[0].split(":")[1].split("-")[0]
        cap_fim, fim = refs[-1].split(":")[0], refs[-1].split(":")[1].split("-")[-1]
        if cap_fim != cap:   # atravessa capítulos: 'Ester 2:7–4:16' (antes saía 'Ester 2:7-16')
            return f"{self.livro} {cap}:{ini}–{cap_fim}:{fim}"
        return f"{self.livro} {cap}:{ini}" + (f"-{fim}" if fim != ini else "")

    def cartao_fala(self, n):
        if 0 < n < self.total:
            return f"Continua na parte {n + 1}. Manda para quem precisa ouvir isso hoje. Comente amém."
        return "Manda para quem precisa ouvir isso hoje. Comente amém."

    def cartao_linhas(self, n):
        meio = self.titulo if n == 0 else (f"Continua na parte {n + 1}" if n < self.total else "Fim da série")
        return [self.faixa(n), meio, "Manda para quem precisa", "ouvir isso hoje. Comente amém."]
