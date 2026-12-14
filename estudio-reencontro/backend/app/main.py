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
from .amostra import QUADROS
from .armazenamento import Armazenamento
from .dominio import ETAPAS, Cena, Visual
from .eventos import Barramento
from .motor_demo import RECEITAS, MotorDemo
from .servico import MAX_VARIACOES, ErroDominio, EstudioServico, motores_padrao
from .trava_gpu import TravaGpu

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
    estilo_id: str | None = None


Bloco = Annotated[str, StringConstraints(min_length=1, max_length=2000)]


class CenaEntrada(BaseModel):
    id: str = Field(default="", pattern=r"^[a-z0-9]{0,12}$")
    n: int = Field(ge=1, le=500)
    frase: str = Field(default="", max_length=2000)
    prompt: str = Field(default="", max_length=3000)
    movimento: str = Field(default="", max_length=1000)
    ref: str = Field(default="", max_length=60)
    titulo: str = Field(default="", max_length=120)


class ApresentacaoEntrada(BaseModel):
    """Sem `musica`: um caminho de arquivo não entra pela API."""

    titulo_serie: str | None = Field(default=None, max_length=80)
    total_partes: int | None = Field(default=None, ge=1, le=999)
    referencia: str | None = Field(default=None, max_length=60)
    gancho: str | None = Field(default=None, max_length=120)
    chamada_final: str | None = Field(default=None, max_length=120)
    linha_final: str | None = Field(default=None, max_length=80)
    comenta: str | None = Field(default=None, max_length=20)
    camera: Literal["pan", "profundidade"] | None = None
    intervalo_blocos: float | None = Field(default=None, ge=0, le=5)


class PedidoGeracao(BaseModel):
    itens: list[str] | None = Field(default=None, min_length=1, max_length=500)
    variacoes: int = Field(default=1, ge=1, le=MAX_VARIACOES)


class Escolha(BaseModel):
    alvo: str
    material_id: str


class Conclusao(BaseModel):
    continuar: bool = False


class PedidoProducao(BaseModel):
    videos: list[str] = Field(min_length=1, max_length=500)


Cor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]


class VisualEntrada(BaseModel):
    """Limites em que o render aprovado continua legível e sem erro."""

    imagem: str = Field(default="", max_length=600)
    cor_destaque: Cor
    cor_texto: Cor
    fonte: Literal["padrao", "cinzel", "georgia", "segoe"]
    legenda: float = Field(ge=0.8, le=1.2)
    fusao: float = Field(ge=0.1, le=1.5)
    musica_lufs: float = Field(ge=-40, le=-22)


class EstiloEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=60, pattern=r"\S")
    visual: VisualEntrada
    camera: Literal["pan", "profundidade"]
    intervalo_blocos: float = Field(ge=0, le=5)
    narrador_id: str | None = None


class PedidoImportacao(BaseModel):
    serie: Serie


class AtualizarVideo(BaseModel):
    titulo: str | None = Field(default=None, min_length=1, max_length=200)
    formatos: list[Formato] | None = Field(default=None, min_length=1)
    narrador_id: str | None = None
    arquivado: bool | None = None
    blocos: list[Bloco] | None = Field(default=None, max_length=60)
    apresentacao: ApresentacaoEntrada | None = None


def _servico_padrao() -> EstudioServico:
    motores = motores_padrao()
    if config.DEMO:
        motores.update({nome: MotorDemo(nome) for nome in RECEITAS})
    return EstudioServico(
        Armazenamento(config.DADOS),
        Barramento(inicio=int(time.time() * 1000)),
        motores=motores,
        pasta_audio=config.DADOS.parent / "audio",
        dono_placa=TravaGpu(config.TRAVA_GPU).dono,
    )


def criar_app(servico: EstudioServico | None = None) -> FastAPI:
    if servico is None:
        servico = _servico_padrao()

    @asynccontextmanager
    async def ciclo(_app: FastAPI) -> AsyncIterator[None]:
        servico.retomar_fila()
        yield

    app = FastAPI(title="Estúdio Reencontro", version="0.9.0", lifespan=ciclo)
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
    def gerar(video_id: str, etapa: str, pedido: PedidoGeracao | None = None) -> dict[str, Any]:
        pedido = pedido or PedidoGeracao()
        geracao = servico.gerar(video_id, etapa, itens=pedido.itens, variacoes=pedido.variacoes)
        return geracao.model_dump(mode="json")

    @app.post("/api/videos/{video_id:path}/etapas/{etapa}/escolher")
    def escolher(video_id: str, etapa: str, corpo: Escolha) -> dict[str, Any]:
        return servico.escolher(video_id, etapa, corpo.alvo, corpo.material_id)

    @app.post("/api/videos/{video_id:path}/etapas/{etapa}/reabrir")
    def reabrir(video_id: str, etapa: str) -> dict[str, Any]:
        return servico.reabrir(video_id, etapa)

    @app.post("/api/videos/{video_id:path}/etapas/{etapa}/aprovar")
    def aprovar(video_id: str, etapa: str, corpo: Conclusao | None = None) -> dict[str, Any]:
        return servico.aprovar(video_id, etapa, continuar=bool(corpo and corpo.continuar))

    @app.post("/api/videos/{video_id:path}/etapas/{etapa}/pular")
    def pular(video_id: str, etapa: str, corpo: Conclusao | None = None) -> dict[str, Any]:
        return servico.pular(video_id, etapa, continuar=bool(corpo and corpo.continuar))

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

    @app.get("/api/materiais/{material_id}")
    def arquivo_do_material(material_id: str) -> FileResponse:
        caminho = servico.arquivo_do_material(material_id)
        return FileResponse(
            caminho,
            media_type=TIPOS_ARQUIVO.get(caminho.suffix.lower(), "application/octet-stream"),
            headers={"Cache-Control": "private, max-age=31536000, immutable"},  # tomada nunca é sobrescrita
        )

    @app.get("/api/narradores")
    def listar_narradores() -> list[dict[str, Any]]:
        return servico.narradores()

    @app.get("/api/estilos")
    def listar_estilos() -> list[dict[str, Any]]:
        return servico.listar_estilos()

    @app.post("/api/estilos", status_code=201)
    def criar_estilo(corpo: EstiloEntrada) -> dict[str, Any]:
        return servico.salvar_estilo(None, **corpo.model_dump())

    @app.put("/api/estilos/{estilo_id}")
    def alterar_estilo(estilo_id: str, corpo: EstiloEntrada) -> dict[str, Any]:
        return servico.salvar_estilo(estilo_id, **corpo.model_dump())

    @app.delete("/api/estilos/{estilo_id}", status_code=204)
    def apagar_estilo(estilo_id: str) -> None:
        servico.apagar_estilo(estilo_id)

    @app.post("/api/estilos/{estilo_id}/aplicar")
    def aplicar_estilo(estilo_id: str, corpo: PedidoProducao) -> dict[str, Any]:
        return servico.aplicar_estilo(estilo_id, corpo.videos)

    @app.post("/api/amostras")
    def fazer_amostra(corpo: VisualEntrada) -> dict[str, Any]:
        chave = servico.fazer_amostra(Visual(**corpo.model_dump()))
        return {"quadros": [f"/api/amostras/{chave}/{n}" for n in range(1, QUADROS + 1)]}

    @app.get("/api/amostras/{chave}/{n}")
    def quadro_da_amostra(chave: str, n: int) -> FileResponse:
        arquivo = servico.amostras.quadro(chave, n)
        if arquivo is None:
            raise HTTPException(status_code=404, detail="Amostra não encontrada")
        return FileResponse(arquivo, media_type="image/jpeg")

    @app.get("/api/importacao")
    def series_do_pipeline() -> list[dict[str, Any]]:
        return servico.series_do_pipeline()

    @app.post("/api/importacao")
    def importar(corpo: PedidoImportacao) -> dict[str, Any]:
        return servico.importar_serie(corpo.serie)

    @app.post("/api/geracoes/{geracao_id}/cancelar")
    def cancelar(geracao_id: str) -> dict[str, Any]:
        return servico.cancelar_geracao(geracao_id).model_dump(mode="json")

    @app.post("/api/geracoes/{geracao_id}/priorizar")
    def priorizar(geracao_id: str) -> list[dict[str, Any]]:
        servico.priorizar(geracao_id)
        return servico.andamento()

    @app.get("/api/producao")
    def andamento() -> list[dict[str, Any]]:
        return servico.andamento()

    @app.post("/api/producao")
    def produzir(pedido: PedidoProducao) -> dict[str, Any]:
        return servico.produzir(pedido.videos)

    @app.get("/api/fila-aprovacao")
    def fila_aprovacao() -> list[dict[str, Any]]:
        return servico.fila_aprovacao()

    @app.get("/api/erros")
    def erros(todos: bool = False) -> list[dict[str, Any]]:
        return servico.erros(todos=todos)

    @app.get("/api/resumo")
    def resumo() -> dict[str, int]:
        return servico.resumo()

    @app.get("/api/maquina")
    def maquina() -> dict[str, Any]:
        return servico.maquina()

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
