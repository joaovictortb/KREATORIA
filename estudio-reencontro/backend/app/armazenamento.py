"""Persistência em SQLite (um registro por vídeo, geração e estilo), com cópia viva em memória.

Cada gravação escreve só o que mudou. Com um único JSON, cada passo de progresso regravava tudo.
Dados da 0.6.0 e anteriores (`estudio.json`) são convertidos na primeira abertura; o JSON fica como cópia.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from collections.abc import Iterable
from pathlib import Path

from . import producao
from .dominio import Estilo, Geracao, Material, Video

SCHEMA_JSON = 1  # formato do arquivo antigo
SCHEMA_VERSAO = 1  # formato do banco (PRAGMA user_version; 0 = banco novo ou conversão interrompida)
TABELAS = {Video: "videos", Geracao: "geracoes", Estilo: "estilos"}
Item = Video | Geracao | Estilo


class Armazenamento:
    def __init__(self, caminho: Path) -> None:
        """`caminho` aceita o nome antigo, terminado em .json: o banco fica ao lado, com final .db."""
        self.caminho = caminho.with_suffix(".db")
        self._json_antigo = caminho.with_suffix(".json")
        self.lock = threading.RLock()
        self.videos: dict[str, Video] = {}
        self.geracoes: dict[str, Geracao] = {}
        self.estilos: dict[str, Estilo] = {}
        self._gravado: dict[tuple[str, str], str] = {}  # último texto gravado, para pular o que não mudou
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.caminho, check_same_thread=False, timeout=30)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=NORMAL")
        self._carregar()

    def _carregar(self) -> None:
        versao = self._db.execute("PRAGMA user_version").fetchone()[0]
        if versao == 0:
            self._criar()
            return
        if versao != SCHEMA_VERSAO:
            raise RuntimeError(f"Schema desconhecido em {self.caminho}: {versao!r}")
        em_ordem = "SELECT id, dados FROM videos ORDER BY json_extract(dados, '$.criado_em')"
        for chave, texto in self._db.execute(em_ordem):
            self.videos[chave] = Video.model_validate_json(texto)
            self._gravado["videos", chave] = texto
        for chave, texto in self._db.execute("SELECT id, dados FROM geracoes"):
            self.geracoes[chave] = Geracao.model_validate_json(texto)
            self._gravado["geracoes", chave] = texto
        with self._db:
            self._criar_tabelas()  # bancos da 0.7 e 0.8 ainda não têm a de estilos
        for chave, texto in self._db.execute("SELECT id, dados FROM estilos"):
            self.estilos[chave] = Estilo.model_validate_json(texto)
            self._gravado["estilos", chave] = texto

    def _criar_tabelas(self) -> None:
        for tabela in TABELAS.values():
            self._db.execute(f"CREATE TABLE IF NOT EXISTS {tabela} (id TEXT PRIMARY KEY, dados TEXT NOT NULL)")

    def _criar(self) -> None:
        """Cria as tabelas e converte o JSON antigo. Tudo ou nada: se falhar no meio, a próxima abertura refaz."""
        if self._json_antigo.is_file():
            dados = json.loads(self._json_antigo.read_text(encoding="utf-8"))
            if dados.get("schema") != SCHEMA_JSON:
                raise RuntimeError(f"Schema desconhecido em {self._json_antigo}: {dados.get('schema')!r}")
            self.videos = {k: Video.model_validate(v) for k, v in dados["videos"].items()}
            self.geracoes = {k: Geracao.model_validate(v) for k, v in dados["geracoes"].items()}
            self._completar_dados_antigos()
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._criar_tabelas()
            novos = self._escrever([*self.videos.values(), *self.geracoes.values()])
            self._db.execute(f"PRAGMA user_version = {SCHEMA_VERSAO}")
        self._gravado |= novos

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

    def salvar(self, *itens: Item) -> None:
        """Chamar com `self.lock` preso. Sem argumentos, confere e grava tudo o que mudou."""
        with self._db:
            novos = self._escrever(
                itens or [*self.videos.values(), *self.geracoes.values(), *self.estilos.values()]
            )
        self._gravado |= novos  # só depois de confirmado no disco

    def apagar_estilo(self, estilo_id: str) -> None:
        with self._db:
            self._db.execute("DELETE FROM estilos WHERE id = ?", (estilo_id,))
        self.estilos.pop(estilo_id, None)
        self._gravado.pop(("estilos", estilo_id), None)

    def _escrever(self, itens: Iterable[Item]) -> dict[tuple[str, str], str]:
        novos = {}
        for item in itens:
            tabela, texto = TABELAS[type(item)], item.model_dump_json()
            if self._gravado.get((tabela, item.id)) != texto:
                self._db.execute(f"INSERT OR REPLACE INTO {tabela} (id, dados) VALUES (?, ?)", (item.id, texto))
                novos[tabela, item.id] = texto
        return novos

    def fechar(self) -> None:
        with self.lock:
            self._db.close()
