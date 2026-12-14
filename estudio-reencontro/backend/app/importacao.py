"""Traz para o painel as séries já feitas no pipeline (pastas com serie.json, roteiro/ e cenas_pN.json).

Só lê o pipeline: os arquivos são copiados para a pasta do painel e os originais não mudam.
"""

from __future__ import annotations

import json
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

from . import producao
from .config import PASTA_PIPELINE
from .dominio import ETAPAS, Apresentacao, Cena, EtapaRegistro, Material, Video, id_video
from .motor_legenda import gravar_legenda
from .pipeline import modulo

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{1,40}")
FORMATOS = {"vertical": "9:16", "horizontal": "16:9"}


def _json(caminho: Path) -> Any:
    return json.loads(caminho.read_text(encoding="utf-8"))


def _partes(pasta: Path) -> list[int]:
    """Partes com roteiro e cenas. A parte 0 é protótipo e fica de fora."""
    achadas = [re.fullmatch(r"cenas_p(\d+)\.json", p.name) for p in pasta.glob("cenas_p*.json")]
    numeros = sorted(int(m[1]) for m in achadas if m)
    return [n for n in numeros if n >= 1 and (pasta / "roteiro" / f"parte{n}.md").is_file()]


def listar(existentes: set[str], raiz: Path = PASTA_PIPELINE) -> list[dict[str, Any]]:
    saida = []
    for arquivo in sorted(raiz.glob("*/serie.json")):
        try:
            cfg = _json(arquivo)
        except (OSError, ValueError):
            continue
        slug = cfg.get("slug", "")
        partes = _partes(arquivo.parent)
        if not SLUG.fullmatch(slug) or slug != arquivo.parent.name or not partes:
            continue  # formato antigo (só "title"/"parts") não tem cenas para importar
        saida.append(
            {
                "serie": slug,
                "titulo": cfg.get("titulo", slug),
                "partes": partes,
                "importadas": [n for n in partes if id_video(slug, n) in existentes],
            }
        )
    return saida


class _Copiador:
    """Copia cada arquivo e registra a tomada, na ordem: a última de cada alvo é a que vale."""

    def __init__(self, video: Video, base: Path, agora: float) -> None:
        self.video, self.base, self.agora = video, base, agora

    def pasta(self, etapa: str) -> Path:
        destino = self.base / self.video.serie / f"p{self.video.parte}" / etapa / "importado"
        destino.mkdir(parents=True, exist_ok=True)
        return destino

    def registrar(self, etapa: str, alvo: str, arquivo: Path) -> None:
        self.agora += 0.001
        self.video.materiais.append(
            Material(
                id=uuid.uuid4().hex[:12],
                etapa=etapa,
                alvo=alvo,
                caminho=arquivo.relative_to(self.base).as_posix(),
                criado_em=self.agora,
                origem=producao.origem(self.video, etapa, alvo),
                meta={"importado": True},
            )
        )

    def trazer(self, etapa: str, alvo: str, origem: Path) -> None:
        if origem.is_file():
            destino = self.pasta(etapa) / origem.name
            shutil.copyfile(origem, destino)
            self.registrar(etapa, alvo, destino)


def importar(serie: str, parte: int, base: Path, agora: float, raiz: Path = PASTA_PIPELINE) -> tuple[Video, list[str]]:
    """Devolve o vídeo pronto para guardar e os avisos do que não coube no painel."""
    pasta = raiz / serie
    s = modulo("serie").Serie.abrir(str(pasta))
    cfg = _json(pasta / f"cenas_p{parte}.json")
    blocos = s.blocos(parte)
    titulos = {b["cenas"][0]: b["titulo"] for b in blocos}
    ordem = [n for b in blocos for n in b["cenas"]]  # a narração manda: a novela abre com a cena 12
    roteiro = {c["n"]: c for c in s.roteiro(parte)}
    cenas_cfg = s.cenas(parte)
    avisos = []
    if any(b.get("quem") or b.get("voz") for b in blocos):
        avisos.append("Vozes e nomes de personagens não são suportados: ao refazer, tudo sai na voz do narrador")
    if fora := sorted(set(roteiro) - set(ordem)):
        avisos.append(f"Cenas fora da narração não foram trazidas: {', '.join(map(str, fora))}")

    final = cfg.get("final") or ["", ""]
    ritmo = s.ritmo
    video = Video(
        id=id_video(serie, parte),
        serie=serie,
        parte=parte,
        titulo=f"{s.titulo} · parte {parte}" if s.total > 1 else s.titulo,
        narrador_id=s.voz,
        criado_em=agora,
        blocos=[b["texto"] for b in blocos],
        apresentacao=Apresentacao(
            titulo_serie=s.titulo,
            total_partes=s.total,
            referencia=s.livro,
            gancho=s.gancho(parte),
            chamada_final=final[0],
            linha_final=final[1],
            comenta=s.comenta(parte),
            camera=s.camera if s.camera == "pan" else "profundidade",
            intervalo_blocos=ritmo.get("gap", 0.35),
            velocidade=ritmo.get("velocidade"),
            pausa_frase=ritmo.get("pausa_frase", 0.0),
            pausa_virgula=ritmo.get("pausa_virgula", 0.0),
            musica=s.musica,
        ),
        cenas=[
            Cena(
                id=uuid.uuid4().hex[:8],
                n=i,
                frase=roteiro[n]["frase"],
                prompt=cenas_cfg.get(n, {}).get("prompt", ""),
                movimento=cenas_cfg.get(n, {}).get("anima") or "",
                ref=s.ref_extenso(roteiro[n]["ref"]),
                titulo=titulos.get(n, ""),
            )
            for i, n in enumerate(ordem, 1)
        ],
    )
    _trazer_arquivos(video, pasta, ordem, _Copiador(video, base, agora))
    _marcar_feitas(video, pasta / f"p{parte}", agora)
    return video, avisos


def _trazer_arquivos(video: Video, pasta: Path, ordem: list[int], copiador: _Copiador) -> None:
    p = pasta / f"p{video.parte}"
    for cena, n in zip(video.cenas, ordem, strict=True):
        if cena.prompt.strip():
            for candidata in sorted((p / "img" / "candidatos").glob(f"cena{n:02d}_v_c*.png")):
                copiador.trazer("imagens", cena.id, candidata)
            copiador.trazer("imagens", cena.id, p / "img" / f"cena{n:02d}_v.png")
        if cena.movimento.strip():
            copiador.trazer("animacao", cena.id, p / "clips" / f"cena{n:02d}_v.mp4")

    tempos = p / "tempos_blocos.json"
    medidos = {t["b"]: t for t in _json(tempos)} if tempos.is_file() else {}
    for i, texto in enumerate(video.blocos, 1):
        t = medidos.get(i)
        if t is None or t["texto"] != texto:
            continue  # áudio de um texto que mudou depois: melhor narrar de novo
        antes = len(video.materiais)
        copiador.trazer("narracao", str(i), p / "voz" / f"bloco{i:02d}.wav")
        if len(video.materiais) > antes:
            srt = gravar_legenda(copiador.pasta("legendas") / f"bloco{i:02d}.srt", t["palavras"])
            copiador.registrar("legendas", str(i), srt)

    prontos = {f: p / f"{video.serie}_parte{video.parte}_{nome}.mp4" for nome, f in FORMATOS.items()}
    video.formatos = [f for f, arquivo in prontos.items() if arquivo.is_file()] or ["9:16"]
    for formato in video.formatos:
        copiador.trazer("montagem", formato, prontos[formato])


def _marcar_feitas(video: Video, p: Path, agora: float) -> None:
    """Só conta como aprovado o que o pipeline prova: texto pronto, imagens com o OK gravado ou vídeo publicado."""
    feitas = ["ideia", "roteiro", "cenas", "personagens"]
    if (p / "publicado.json").is_file():
        feitas = list(ETAPAS)
    elif (p / "imagens_aprovadas.txt").is_file() and not producao.pendentes(video, "imagens"):
        feitas.append("imagens")
    for etapa in feitas:
        video.etapas[etapa] = EtapaRegistro(aprovada_em=agora)
    if not producao.alvos(video, "animacao"):
        video.etapas["animacao"] = EtapaRegistro(pulada=True)
