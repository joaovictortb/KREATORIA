"""Persistência em um único arquivo JSON versionado, com escrita atômica."""

from __future__ import annotations

import json
import os
import threading
import uuid
from pathlib import Path

from . import producao
from .dominio import Geracao, Material, Video

SCHEMA_VERSAO = 1


class Armazenamento:
    def __init__(self, caminho: Path) -> None:
        self.caminho = caminho
        self.lock = threading.RLock()
        self.videos: dict[str, Video] = {}
        self.geracoes: dict[str, Geracao] = {}
        self._carregar()

    def _carregar(self) -> None:
        if not self.caminho.exists():
            return
        dados = json.loads(self.caminho.read_text(encoding="utf-8"))
        if dados.get("schema") != SCHEMA_VERSAO:
            raise RuntimeError(f"Schema desconhecido em {self.caminho}: {dados.get('schema')!r}")
        self.videos = {k: Video.model_validate(v) for k, v in dados["videos"].items()}
        self.geracoes = {k: Geracao.model_validate(v) for k, v in dados["geracoes"].items()}
        self._completar_dados_antigos()

    def _completar_dados_antigos(self) -> None:
        """Dados até a 0.5.0: cenas sem id e arquivos que só existiam dentro da geração."""
        for video in self.videos.values():
            for cena in video.cenas:
                cena.id = cena.id or uuid.uuid4().hex[:8]
        for geracao in sorted(self.geracoes.values(), key=lambda g: g.criada_em):
            dono = self.videos.get(geracao.video_id)
            if geracao.alvos or dono is None:
                continue  # a partir da 0.6.0 toda geração guarda os alvos
            geracao.alvos = producao.alvos(dono, geracao.etapa)[: len(geracao.arquivos)]
            for alvo, caminho in zip(geracao.alvos, geracao.arquivos, strict=False):
                dono.materiais.append(
                    Material(
                        id=uuid.uuid4().hex[:12],
                        etapa=geracao.etapa,
                        alvo=alvo,
                        caminho=caminho,
                        criado_em=geracao.fim or geracao.criada_em,
                        geracao_id=geracao.id,
                    )
                )

    def salvar(self) -> None:
        """Chamar com `self.lock` preso. Escreve em arquivo temporário e troca atomicamente."""
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        conteudo = {
            "schema": SCHEMA_VERSAO,
            "videos": {k: v.model_dump(mode="json") for k, v in self.videos.items()},
            "geracoes": {k: g.model_dump(mode="json") for k, g in self.geracoes.items()},
        }
        temporario = self.caminho.with_suffix(".tmp")
        temporario.write_text(json.dumps(conteudo, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporario, self.caminho)
