"""API HTTP do Estúdio Reencontro. Escuta só em 127.0.0.1 (ver README)."""

from __future__ import annotations

import json
import time
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated, Any, Literal

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, StringConstraints

from . import config
from .armazenamento import Armazenamento
from .dominio import ETAPAS, Cena
from .eventos import Barramento
from .motor_demo import RECEITAS, MotorDemo
from .servico import ErroDominio, EstudioServico, motores_padrao

FRONT_DIST = config.RAIZ / "frontend" / "dist"

TIPOS_ARQUIVO = {
    ".wav": "audio/wav",
    ".png": "image/png",
    ".mp4": "video/mp4",
    ".srt": "application/x-subrip; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}

Serie = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{1,40}$")]
Formato = Literal["9:16", "16:9"]


class CriarVideo(BaseModel):
    serie: Serie
    parte: int = Field(ge=1, le=999)
    titulo: str = Field(min_length=1, max_length=200)
    formatos: list[Formato] = Field(default_factory=lambda: ["9:16"], min_length=1)


Bloco = Annotated[str, StringConstraints(min_length=1, max_length=2000)]


class CenaEntrada(BaseModel):
    n: int = Field(ge=1, le=500)
    frase: str = Field(default="", max_length=500)
    prompt: str = Field(default="", max_length=1000)


class AtualizarVideo(BaseModel):
    titulo: str | None = Field(default=None, min_length=1, max_length=200)
    formatos: list[Formato] | None = Field(default=None, min_length=1)
    narrador_id: str | None = None
    arquivado: bool | None = None
    blocos: list[Bloco] | None = Field(default=None, max_length=60)


def _servico_padrao() -> EstudioServico:
    motores = motores_padrao()
    if config.DEMO:
        motores.update({nome: MotorDemo(nome) for nome in RECEITAS})
    return EstudioServico(
        Armazenamento(config.DADOS),
        Barramento(inicio=int(time.time() * 1000)),
        motores=motores,
        pasta_audio=config.DADOS.parent / "audio",
    )


def criar_app(servico: EstudioServico | None = None) -> FastAPI:
    if servico is None:
        servico = _servico_padrao()

    @asynccontextmanager
    async def ciclo(_app: FastAPI) -> AsyncIterator[None]:
        servico.encerrar_interrompidas()
        yield

    app = FastAPI(title="Estúdio Reencontro", version="0.5.0", lifespan=ciclo)
    app.state.servico = servico

    @app.exception_handler(ErroDominio)
    async def _erro_dominio(_req: Any, exc: ErroDominio) -> JSONResponse:
        return JSONResponse(status_code=exc.codigo, content={"detail": exc.mensagem})

    @app.get("/api/estado")
    def estado() -> dict[str, Any]:
        return servico.estado()

    @app.get("/api/config")
    def configuracao() -> dict[str, Any]:
        return {"demo": config.DEMO}

    @app.get("/api/videos")
    def listar_videos(
        status: str | None = None,
        serie: str | None = None,
        etapa: str | None = None,
        busca: str | None = Query(default=None, max_length=100),
        arquivado: bool = False,
    ) -> list[dict[str, Any]]:
        return servico.listar_videos(status=status, serie=serie, etapa=etapa, busca=busca, arquivado=arquivado)

    @app.post("/api/videos", status_code=201)
    def criar_video(corpo: CriarVideo) -> dict[str, Any]:
        return servico.criar_video(**corpo.model_dump())

    @app.post("/api/videos/{video_id:path}/etapas/{etapa}/gerar")
    def gerar(video_id: str, etapa: str) -> dict[str, Any]:
        return servico.gerar(video_id, etapa).model_dump(mode="json")

    @app.post("/api/videos/{video_id:path}/etapas/{etapa}/aprovar")
    def aprovar(video_id: str, etapa: str) -> dict[str, Any]:
        return servico.aprovar(video_id, etapa)

    @app.post("/api/videos/{video_id:path}/etapas/{etapa}/pular")
    def pular(video_id: str, etapa: str) -> dict[str, Any]:
        return servico.pular(video_id, etapa)

    @app.put("/api/videos/{video_id:path}/cenas")
    def definir_cenas(video_id: str, corpo: list[CenaEntrada]) -> dict[str, Any]:
        return servico.definir_cenas(video_id, [Cena(**c.model_dump()) for c in corpo])

    @app.get("/api/videos/{video_id:path}")
    def detalhe(video_id: str) -> dict[str, Any]:
        return servico.detalhe(video_id)

    @app.patch("/api/videos/{video_id:path}")
    def atualizar(video_id: str, corpo: AtualizarVideo) -> dict[str, Any]:
        return servico.atualizar_video(video_id, **corpo.model_dump(exclude_unset=True))

    @app.get("/api/geracoes")
    def geracoes(ativas: bool = False) -> list[dict[str, Any]]:
        return servico.geracoes(ativas=ativas)

    @app.get("/api/geracoes/{geracao_id}/arquivos/{indice}")
    def arquivo_da_geracao(geracao_id: str, indice: int) -> FileResponse:
        caminho = servico.arquivo_da_geracao(geracao_id, indice)
        return FileResponse(caminho, media_type=TIPOS_ARQUIVO.get(caminho.suffix.lower(), "application/octet-stream"))

    @app.post("/api/geracoes/{geracao_id}/cancelar")
    def cancelar(geracao_id: str) -> dict[str, Any]:
        return servico.cancelar_geracao(geracao_id).model_dump(mode="json")

    @app.get("/api/fila-aprovacao")
    def fila_aprovacao() -> list[dict[str, Any]]:
        return servico.fila_aprovacao()

    @app.get("/api/erros")
    def erros() -> list[dict[str, Any]]:
        return servico.erros()

    @app.get("/api/etapas")
    def etapas() -> list[str]:
        return list(ETAPAS)

    @app.get("/eventos")
    def eventos(last_event_id: Annotated[str | None, Header()] = None) -> StreamingResponse:
        try:
            inicial = int(last_event_id or servico.bus.ultimo_id)
        except ValueError:
            inicial = servico.bus.ultimo_id
        return StreamingResponse(
            _fluxo_sse(servico.bus, inicial),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    if FRONT_DIST.is_dir():
        _montar_front(app)

    return app


def _montar_front(app: FastAPI) -> None:
    """Serve o build do front. Rotas do SPA (ex.: /videos/x/1) caem no index.html para F5 e deep link."""
    raiz = FRONT_DIST.resolve()
    indice = raiz / "index.html"

    @app.get("/{caminho:path}", include_in_schema=False)
    def front(caminho: str) -> FileResponse:
        if caminho == "api" or caminho.startswith("api/") or caminho == "eventos":
            raise HTTPException(status_code=404, detail="Rota não encontrada")
        alvo = (raiz / caminho).resolve()
        if caminho and alvo.is_file() and raiz in alvo.parents:
            return FileResponse(alvo)
        return FileResponse(indice)


def _fluxo_sse(bus: Barramento, visto: int) -> Iterator[str]:
    yield "retry: 2000\n\n"
    while True:
        if bus.perdeu_eventos(visto):  # backend reiniciou ou a ausência foi longa: a tela recarrega tudo
            visto = bus.ultimo_id
            yield f"id: {visto}\nevent: ressincronizar\ndata: {{}}\n\n"
        eventos = bus.desde(visto, espera_s=1.0)
        if not eventos:
            yield "event: batida\ndata: {}\n\n"
            continue
        for id_evento, tipo, dados in eventos:
            visto = id_evento
            yield f"id: {id_evento}\nevent: {tipo}\ndata: {json.dumps(dados, ensure_ascii=False)}\n\n"


app = criar_app()
