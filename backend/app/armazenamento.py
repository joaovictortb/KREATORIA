"""Persistência em um único arquivo JSON versionado, com escrita atômica."""

from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from .dominio import Geracao, Video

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
