"""Prepara a montagem: junta cenas, blocos e materiais numa pasta de série que `estudio.render_jose` entende.

O visual do vídeo é o do pipeline aprovado. Aqui só se decide o que entra e se confere se está tudo lá.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import producao
from .config import MUSICA
from .dominio import Cena, Video, Visual

CHAMADA_PADRAO = "Manda para quem precisa ouvir isso hoje."


class ErroMontagem(RuntimeError):
    """Falta algo para montar. A mensagem diz o que fazer."""


def arquivo_palavras(arquivo: Path) -> Path:
    """Tempo de cada palavra, gravado ao lado do áudio ou da legenda."""
    return arquivo.with_suffix(".palavras.json")


def _norm(palavra: str) -> str:
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", palavra.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", sem_acento)


def distribuir(blocos: list[str], cenas: list[Cena]) -> list[list[tuple[Cena, str]]]:
    """Encaixa as frases das cenas no texto dos blocos, na ordem. Pontuação e maiúsculas não contam.

    Devolve, por bloco, [(cena, trecho do bloco)]. O trecho vem do bloco para casar com o tempo das palavras.
    """
    fila = [c for c in sorted(cenas, key=lambda c: c.n) if any(_norm(p) for p in c.frase.split())]
    saida = []
    for b, bloco in enumerate(blocos, 1):
        palavras = bloco.split()
        i = 0
        trechos: list[tuple[Cena, str]] = []
        while any(_norm(p) for p in palavras[i:]):
            if not fila:
                raise ErroMontagem(f"Falta cena para o bloco {b}, a partir de “{' '.join(palavras[i : i + 6])}…”")
            cena = fila.pop(0)
            inicio = i
            for esperada in filter(None, map(_norm, cena.frase.split())):
                while i < len(palavras) and not _norm(palavras[i]):
                    i += 1
                if i >= len(palavras) or _norm(palavras[i]) != esperada:
                    perto = " ".join(palavras[max(inicio, i - 2) : i + 4]) or "fim do bloco"
                    raise ErroMontagem(
                        f"A frase da cena {cena.n} não bate com a narração do bloco {b}, perto de “{perto}”"
                    )
                i += 1
            while i < len(palavras) and not _norm(palavras[i]):  # travessão solto fica com a frase anterior
                i += 1
            trechos.append((cena, " ".join(palavras[inicio:i])))
        if not trechos:
            raise ErroMontagem(f"O bloco {b} não tem palavras")
        saida.append(trechos)
    if fila:
        raise ErroMontagem(f"A cena {fila[0].n} tem uma frase que não está na narração")
    return saida


def conferir_frases(video: Video) -> str | None:
    """Problema no encaixe entre cenas e narração, ou None. Sem cenas ou sem texto, nada a conferir."""
    if not video.blocos or not any(c.frase.strip() for c in video.cenas):
        return None
    try:
        distribuir(video.blocos, video.cenas)
    except ErroMontagem as exc:
        return str(exc)
    return None


@dataclass(frozen=True)
class Plano:
    serie: dict[str, Any]
    cenas: dict[str, Any]
    roteiro: str
    blocos: list[dict[str, Any]]
    imagens: dict[int, Path]
    clipes: dict[int, Path]
    visual: dict[str, Any] | None = None  # None = o visual do pipeline, sem tocar em nada


def _musica(video: Video) -> Path:
    for caminho in (video.apresentacao.musica, str(MUSICA)):
        if caminho and Path(caminho).is_file():
            return Path(caminho)
    raise ErroMontagem(f"Música de fundo não encontrada: {MUSICA} (defina ESTUDIO_MUSICA)")


def planejar(video: Video, base: Path) -> Plano:
    """Confere tudo antes de ocupar a máquina com o render."""
    a = video.apresentacao
    total = max(video.parte, a.total_partes or 1)
    titulo = a.titulo_serie or video.titulo
    blocos: list[dict[str, Any]] = []
    imagens: dict[int, Path] = {}
    clipes: dict[int, Path] = {}
    linhas: list[str] = []
    for b, trechos in enumerate(distribuir(video.blocos, video.cenas), 1):
        audio = producao.escolhido(video, "narracao", str(b))
        legenda = producao.escolhido(video, "legendas", str(b))
        if audio is None or not (base / audio.caminho).is_file():
            raise ErroMontagem(f"Falta o áudio do bloco {b}")
        arquivo = arquivo_palavras(base / legenda.caminho) if legenda else None
        if arquivo is None or not arquivo.is_file():
            raise ErroMontagem(f"Falta o tempo das palavras do bloco {b}: gere a legenda dele de novo")
        palavras = json.loads(arquivo.read_text(encoding="utf-8"))
        if len(palavras) != len(video.blocos[b - 1].split()):
            raise ErroMontagem(f"A legenda do bloco {b} é de outro texto: gere de novo")
        for cena, trecho in trechos:
            imagem = producao.escolhido(video, "imagens", cena.id)
            if imagem is None or not (base / imagem.caminho).is_file():
                raise ErroMontagem(f"A cena {cena.n} não tem imagem")
            imagens[cena.n] = base / imagem.caminho
            clipe = producao.clipe_da_cena(video, cena.id)
            if clipe and (base / clipe.caminho).is_file():
                clipes[cena.n] = base / clipe.caminho
            linhas.append(f"| {cena.n} | {trecho.replace('|', '/')} | Ref 1:1 | - | - |")
        blocos.append(
            {
                "b": b,
                "cenas": [c.n for c, _ in trechos],
                "frases": [t for _, t in trechos],
                "texto": video.blocos[b - 1],
                "titulo": trechos[0][0].titulo,
                "ref": juntar_refs([c.ref for c, _ in trechos if c.ref]) or a.referencia or titulo,
                "wav": str((base / audio.caminho).resolve()),
                "palavras": palavras,
            }
        )
    if not blocos:
        raise ErroMontagem("Sem texto de narração para montar")
    linha = a.linha_final or (f"Continua na Parte {video.parte + 1}" if video.parte < total else titulo)
    return Plano(
        serie={
            "slug": video.serie,
            "titulo": titulo,
            # O render exige livro e abreviação para uma referência que a placa final abaixo substitui.
            "livro": titulo,
            "abrev": "Ref",
            "total": total,
            "voz": "",
            "musica": str(_musica(video)),
            "credito_musica": "",
            "formato": "jose",
            "camera": a.camera,
            "ritmo": {"gap": a.intervalo_blocos},
        },
        cenas={
            "cenas": {str(n): {} for n in imagens},
            "gancho": a.gancho,
            "comenta": a.comenta,
            "final": [a.chamada_final or CHAMADA_PADRAO, linha],
        },
        roteiro="\n".join(linhas) + "\n",
        blocos=blocos,
        imagens=imagens,
        clipes=clipes,
        visual=video.visual.model_dump() if video.visual != Visual() else None,
    )


def juntar_refs(refs: list[str]) -> str:
    """["Gn 12:1", "Gn 12:4-5"] -> "Gn 12:1-5". Se não forem do mesmo capítulo, fica a primeira."""
    achados = [re.fullmatch(r"(.+:)(\d+)(?:-(\d+))?", r.strip()) for r in refs]
    partes = [p for p in achados if p]
    if not partes or len(partes) != len(refs) or len({p[1] for p in partes}) > 1:
        return refs[0] if refs else ""
    inicio, fim = partes[0][2], partes[-1][3] or partes[-1][2]
    return partes[0][1] + inicio + (f"-{fim}" if fim != inicio else "")


def _trazer(origem: Path, destino: Path) -> None:
    """Link físico quando dá (não gasta disco); senão, cópia."""
    try:
        os.link(origem, destino)
    except OSError:
        shutil.copyfile(origem, destino)


def escrever_pasta(plano: Plano, pasta: Path, parte: int) -> None:
    def gravar(caminho: Path, dados: Any) -> None:
        caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")

    saida = pasta / f"p{parte}"
    for sub in (pasta / "roteiro", saida / "img", saida / "clips"):
        sub.mkdir(parents=True, exist_ok=True)
    gravar(pasta / "serie.json", plano.serie)
    gravar(pasta / f"cenas_p{parte}.json", plano.cenas)
    gravar(saida / "tempos_blocos.json", plano.blocos)
    if plano.visual:
        gravar(pasta / "visual.json", plano.visual)
    (pasta / "roteiro" / f"parte{parte}.md").write_text(plano.roteiro, encoding="utf-8")
    for n, arquivo in plano.imagens.items():
        _trazer(arquivo, saida / "img" / f"cena{n:02d}_v.png")
    for n, arquivo in plano.clipes.items():
        _trazer(arquivo, saida / "clips" / f"cena{n:02d}_v.mp4")
