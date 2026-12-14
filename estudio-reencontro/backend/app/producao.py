"""O que cada etapa precisa produzir e qual material vale agora. Funções puras sobre `Video`.

- alvo: uma unidade de trabalho da etapa (id da cena, número do bloco de narração, formato do vídeo).
- tomada: um arquivo gerado para um alvo. Todas ficam guardadas; uma é a escolhida.
- origem: resumo do que a tomada usou (texto, imagem escolhida...). Mudou a origem, a tomada está desatualizada.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .dominio import Cena, Material, Video, Visual
from .estilos import prompt_final

ALVO_UNICO = "1"
ETAPAS_COM_MATERIAL = ("imagens", "animacao", "narracao", "legendas", "montagem", "capa")
# Nestas etapas, tomada desatualizada não serve: o áudio diria outro texto. Em imagens é só um aviso,
# porque ajustar uma palavra do prompt não invalida uma imagem que já agradou.
EXIGEM_ATUAL = frozenset({"animacao", "narracao", "legendas", "montagem", "capa"})


def _resumo(*partes: Any) -> str:
    return hashlib.sha1(json.dumps(partes, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def _id(material: Material | None) -> str | None:
    return material.id if material else None


def cena_por_id(video: Video, alvo: str) -> Cena | None:
    return next((c for c in video.cenas if c.id == alvo), None)


def alvos(video: Video, etapa: str) -> list[str]:
    """Unidades que a etapa precisa entregar, na ordem. Vazio para etapas sem arquivo."""
    cenas = sorted(video.cenas, key=lambda c: c.n)
    if etapa == "imagens":
        return [c.id for c in cenas if c.prompt.strip()]
    if etapa == "animacao":
        return [c.id for c in cenas if c.movimento.strip()]
    if etapa in ("narracao", "legendas"):
        return [str(i) for i in range(1, len(video.blocos) + 1)]
    if etapa == "montagem":
        return list(video.formatos)
    if etapa == "capa":
        return [ALVO_UNICO]
    return []


def numero(video: Video, etapa: str, alvo: str) -> int:
    """Número usado nos nomes de arquivo e na tela."""
    cena = cena_por_id(video, alvo) if etapa in ("imagens", "animacao") else None
    return cena.n if cena else alvos(video, etapa).index(alvo) + 1


def texto_do_alvo(video: Video, etapa: str, alvo: str) -> str:
    if etapa in ("narracao", "legendas"):
        return video.blocos[int(alvo) - 1]
    cena = cena_por_id(video, alvo)
    if cena is None:
        return ""
    return cena.movimento if etapa == "animacao" else prompt_final(cena.prompt, video.visual.imagem)


def clipe_da_cena(video: Video, cena_id: str) -> Material | None:
    """Clipe que entra na montagem. Etapa pulada ou cena sem movimento = imagem parada."""
    registro = video.etapas.get("animacao")
    if (registro and registro.pulada) or cena_id not in alvos(video, "animacao"):
        return None
    return escolhido(video, "animacao", cena_id)


def origem(video: Video, etapa: str, alvo: str) -> str:
    a = video.apresentacao
    if etapa == "imagens":
        return _resumo(texto_do_alvo(video, etapa, alvo))
    if etapa == "animacao":
        return _resumo(texto_do_alvo(video, etapa, alvo), _id(escolhido(video, "imagens", alvo)))
    if etapa == "narracao":
        ritmo = [a.velocidade, a.pausa_frase, a.pausa_virgula]
        return _resumo(texto_do_alvo(video, etapa, alvo), video.narrador_id or "", ritmo)
    if etapa == "legendas":
        return _resumo(_id(escolhido(video, "narracao", alvo)))
    if etapa == "montagem":
        cenas = [
            [c.n, c.frase, c.ref, c.titulo, _id(escolhido(video, "imagens", c.id)), _id(clipe_da_cena(video, c.id))]
            for c in sorted(video.cenas, key=lambda c: c.n)
        ]
        falas = [
            [b, _id(escolhido(video, "narracao", str(i))), _id(escolhido(video, "legendas", str(i)))]
            for i, b in enumerate(video.blocos, 1)
        ]
        # O estilo da pintura já conta pelas imagens escolhidas. Visual padrão fica fora do resumo: vídeos
        # montados antes de existirem estilos continuam valendo.
        visual = video.visual.model_dump(exclude={"imagem"})
        extra = [visual] if visual != Visual().model_dump(exclude={"imagem"}) else []
        return _resumo(alvo, video.titulo, a.model_dump(), cenas, falas, *extra)
    return _resumo(_id(escolhido(video, "montagem", video.formatos[0])))


def tomadas(video: Video, etapa: str, alvo: str) -> list[Material]:
    """Tomadas do alvo, a mais recente primeiro."""
    daqui = [m for m in video.materiais if m.etapa == etapa]
    if etapa == "narracao" and daqui:
        # Bloco é só uma posição na lista. Se um bloco foi inserido antes, o áudio acompanha o texto.
        esperada = origem(video, etapa, alvo)
        achadas = [m for m in daqui if m.origem == esperada or m.alvo == alvo]
    else:
        achadas = [m for m in daqui if m.alvo == alvo]
    return sorted(achadas, key=lambda m: m.criado_em, reverse=True)


def atualizada(video: Video, etapa: str, alvo: str, material: Material) -> bool:
    """Material sem origem (criado antes deste controle) é aceito como está."""
    return material.origem is None or material.origem == origem(video, etapa, alvo)


def escolhido(video: Video, etapa: str, alvo: str) -> Material | None:
    """A tomada escolhida pelo João; sem escolha, a mais recente."""
    lista = tomadas(video, etapa, alvo)
    if not lista:
        return None
    marcada = video.escolhas.get(f"{etapa}:{alvo}")
    for material in lista:
        if material.id == marcada and (etapa != "narracao" or atualizada(video, etapa, alvo, material)):
            return material
    if etapa == "narracao":
        return next((m for m in lista if atualizada(video, etapa, alvo, m)), lista[0])
    return lista[0]


def pendentes(video: Video, etapa: str) -> list[str]:
    """Alvos que ainda não têm material válido."""
    faltam = []
    for alvo in alvos(video, etapa):
        material = escolhido(video, etapa, alvo)
        if material is None or (etapa in EXIGEM_ATUAL and not atualizada(video, etapa, alvo, material)):
            faltam.append(alvo)
    return faltam


def desatualizadas(video: Video) -> set[str]:
    """Etapas com alguma tomada em uso feita com dados que já mudaram."""
    return {
        etapa
        for etapa in ETAPAS_COM_MATERIAL
        for alvo in alvos(video, etapa)
        if (m := escolhido(video, etapa, alvo)) and not atualizada(video, etapa, alvo, m)
    }


def visao_materiais(video: Video) -> dict[str, list[dict[str, Any]]]:
    """Para a tela: por etapa, cada alvo com suas tomadas e a escolhida."""
    saida: dict[str, list[dict[str, Any]]] = {}
    for etapa in ETAPAS_COM_MATERIAL:
        itens = []
        for alvo in alvos(video, etapa):
            escolha = escolhido(video, etapa, alvo)
            itens.append(
                {
                    "alvo": alvo,
                    "n": numero(video, etapa, alvo),
                    "escolhido": _id(escolha),
                    "desatualizado": escolha is not None and not atualizada(video, etapa, alvo, escolha),
                    "tomadas": [
                        {"id": m.id, "criado_em": m.criado_em, "meta": m.meta} for m in tomadas(video, etapa, alvo)
                    ],
                }
            )
        saida[etapa] = itens
    return saida
