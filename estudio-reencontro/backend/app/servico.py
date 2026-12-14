"""Regras de negócio do estúdio. Único ponto que muda o estado persistido."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable, Iterable
from pathlib import Path
from statistics import median
from typing import Any, Protocol

from . import estilos, importacao, producao
from .amostra import Amostras, ErroAmostra
from .armazenamento import Armazenamento
from .config import DADOS, PROCESSADOR_SIMULTANEAS, TRAVA_GPU
from .contexto import ContextoGeracao, Trabalho
from .dominio import (
    ATIVAS,
    DEPENDE_DE,
    ETAPAS,
    ETAPAS_COM_VERSAO_MANUAL,
    ETAPAS_OPCIONAIS,
    MOTOR_DA_ETAPA,
    Apresentacao,
    Cena,
    Estilo,
    EtapaRegistro,
    EtapaStatus,
    Geracao,
    GeracaoStatus,
    Material,
    Situacao,
    Video,
    Visual,
    concluida,
    dependencias_em_aberto,
    dependentes,
    derivar_situacao,
    id_video,
)
from .eventos import Barramento
from .fila import PLACA, Fila, Pedido
from .montagem import ErroMontagem, conferir_frases, planejar
from .motor_flux import MotorFlux, ProcessoResidente
from .motor_legenda import MotorWhisper
from .motor_narrador import MotorNarracao
from .motor_video import MotorCapa, MotorClipe, MotorMontagem
from .motor_voz import MotorVoxCPM2
from .motores import GpuLeitura, ler_gpu, voice_studio_ativo
from .pipeline import narradores
from .trava_gpu import TravaGpu

STATUS_CONCLUIDOS = frozenset({EtapaStatus.APROVADA, EtapaStatus.PULADA})
PASTA_AUDIO_PADRAO = DADOS.parent / "audio"
# Etapa que consome o material escolhido de outra etapa.
ENTRADA_DA_ETAPA = {"legendas": "narracao", "animacao": "imagens", "capa": "montagem"}
SEM_ALVO = {
    "narracao": "Sem texto de narração: informe os blocos antes de gerar",
    "imagens": "Sem cenas com prompt de imagem: cadastre as cenas antes de gerar",
    "animacao": "Nenhuma cena tem movimento: descreva o movimento de uma cena ou pule a etapa",
    "legendas": "Sem texto de narração para legendar",
}
NOME_ETAPA = {
    "roteiro": "Roteiro",
    "imagens": "Imagens",
    "animacao": "Animação",
    "narracao": "Narração",
    "legendas": "Legendas",
    "montagem": "Montagem",
    "capa": "Capa",
}
PASSO_SEMENTE = 7919
MAX_VARIACOES = 4
MIN_MEDICOES = 3  # com menos que isso, o tempo por item aparece como "Não medido"
NOME_RECURSO = {PLACA: "placa de vídeo"}
# Do que mais pede atenção ao que menos pede: o status do vídeo é o da frente mais urgente.
URGENCIA = (
    EtapaStatus.TRAVADA,
    EtapaStatus.ERRO,
    EtapaStatus.AGUARDANDO,
    EtapaStatus.GERANDO,
    EtapaStatus.NA_FILA,
    EtapaStatus.PRONTA,
)
Grupos = dict[str, dict[str, list[Geracao]]]  # vídeo -> etapa -> gerações, a mais recente primeiro


class ErroDominio(Exception):
    """Erro de regra de negócio. `codigo` é o status HTTP sugerido."""

    def __init__(self, codigo: int, mensagem: str) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem


class Motor(Protocol):
    nome: str

    def iniciar(self, contexto: ContextoGeracao) -> None:
        """Dispara o trabalho. Lança exceção se o motor não puder começar."""
        ...


class MotorNaoConectado:
    """Placeholder honesto: o motor real ainda não foi ligado a este backend."""

    def __init__(self, nome: str) -> None:
        self.nome = nome

    def iniciar(self, contexto: ContextoGeracao) -> None:
        raise RuntimeError(f"Motor '{self.nome}' ainda não está conectado ao backend novo.")


def motores_padrao() -> dict[str, Motor]:
    motores: dict[str, Motor] = {nome: MotorNaoConectado(nome) for nome in set(MOTOR_DA_ETAPA.values())}
    trava = TravaGpu(TRAVA_GPU)
    residente = ProcessoResidente(trava=trava)
    # Flux (~16 GB de RAM) e Voice Studio (~14 GB) não cabem juntos: a narração descarrega o Flux antes.
    studio = MotorVoxCPM2(trava=trava, liberar_memoria=residente.encerrar)
    motores["voxcpm2"] = MotorNarracao(studio, trava=trava, liberar_memoria=residente.encerrar)
    motores["ltx"] = MotorClipe(trava=trava, liberar_memoria=residente.encerrar)
    motores["ffmpeg"] = MotorMontagem()
    motores["capa"] = MotorCapa()
    motores["whisper"] = MotorWhisper()
    motores["flux"] = MotorFlux(residente)
    return dict(sorted(motores.items()))


class EstudioServico:
    def __init__(
        self,
        store: Armazenamento,
        bus: Barramento,
        motores: dict[str, Motor] | None = None,
        relogio: Callable[[], float] = time.time,
        gpu: Callable[[], GpuLeitura | None] = ler_gpu,
        voice_studio: Callable[[], bool] = voice_studio_ativo,
        pasta_audio: Path = PASTA_AUDIO_PADRAO,
        processador: int = PROCESSADOR_SIMULTANEAS,
        dono_placa: Callable[[], str | None] = lambda: None,
    ) -> None:
        """`dono_placa` diz qual programa segura a trava da placa, para explicar a espera na tela."""
        self.store = store
        self.bus = bus
        self.motores = motores if motores is not None else motores_padrao()
        self.agora = relogio
        self._gpu = gpu
        self._voice_studio = voice_studio
        self.pasta_audio = pasta_audio
        self.amostras = Amostras(pasta_audio.parent / "amostras")
        self._dono_placa = dono_placa
        self.fila = Fila(store.lock, processador, ao_iniciar=self._marcar_inicio)

    # ---------- leitura ----------

    def _motor_da_etapa(self, etapa: str) -> str | None:
        """Motor em uso na etapa, ou None se ela é feita à mão (ex.: roteiro sem IA conectada)."""
        nome = MOTOR_DA_ETAPA.get(etapa)
        if nome is not None and etapa in ETAPAS_COM_VERSAO_MANUAL:
            motor = self.motores.get(nome)
            if motor is None or isinstance(motor, MotorNaoConectado):
                return None
        return nome

    def _geracoes_da_etapa(self, video_id: str, etapa: str) -> list[Geracao]:
        itens = [g for g in self.store.geracoes.values() if g.video_id == video_id and g.etapa == etapa]
        return sorted(itens, key=lambda g: g.criada_em, reverse=True)

    def _agrupar(self, video_id: str | None = None) -> Grupos:
        """Uma passada só por todas as gerações: a lista de vídeos não pode varrê-las a cada etapa."""
        grupos: Grupos = {}
        for g in sorted(self.store.geracoes.values(), key=lambda g: g.criada_em, reverse=True):
            if video_id is None or g.video_id == video_id:
                grupos.setdefault(g.video_id, {}).setdefault(g.etapa, []).append(g)
        return grupos

    def _situacoes(self, video: Video, agora: float, grupos: Grupos | None = None) -> dict[str, Situacao]:
        das_etapas = (grupos if grupos is not None else self._agrupar(video.id)).get(video.id, {})
        situacoes: dict[str, Situacao] = {}
        for etapa in ETAPAS:
            # Etapa manual: uma falha antiga de motor não pode impedir a aprovação.
            geracoes = das_etapas.get(etapa, []) if self._motor_da_etapa(etapa) else []
            posicoes = []
            for g in geracoes:
                if g.status in ATIVAS and (lugar := self.fila.posicao(g.id)):
                    g.heartbeat = agora  # esperar a vez na fila do painel não é silêncio do motor
                    posicoes.append(lugar)
            situacao = derivar_situacao(
                registro=video.etapas.get(etapa, EtapaRegistro()),
                anterior_ok=not dependencias_em_aberto(video, etapa),
                geracoes=geracoes,
                cenas=video.cenas,
                agora=agora,
                total=len(producao.alvos(video, etapa)),
                faltam=len(producao.pendentes(video, etapa)),
            )
            if situacao.status == EtapaStatus.NA_FILA and posicoes:
                lugar, recurso = min(posicoes)
                situacao = Situacao(EtapaStatus.NA_FILA, f"{lugar}º na fila ({NOME_RECURSO.get(recurso, recurso)})")
            situacoes[etapa] = situacao
        return situacoes

    def _etapa_atual(self, situacoes: dict[str, Situacao]) -> str | None:
        for etapa in ETAPAS:
            if situacoes[etapa].status not in STATUS_CONCLUIDOS:
                return etapa
        return None

    def _visao(self, video: Video, agora: float, grupos: Grupos | None = None) -> dict[str, Any]:
        grupos = grupos if grupos is not None else self._agrupar(video.id)
        situacoes = self._situacoes(video, agora, grupos)
        atual = self._etapa_atual(situacoes)
        etapas = []
        for etapa in ETAPAS:
            s = situacoes[etapa]
            ultima = grupos.get(video.id, {}).get(etapa)
            etapas.append(
                {
                    "etapa": etapa,
                    "status": s.status.value,
                    "motivo": s.motivo,
                    "acao": s.acao,
                    "motor": self._motor_da_etapa(etapa),
                    "ultima_geracao_id": ultima[0].id if ultima else None,
                    "opcional": etapa in ETAPAS_OPCIONAIS,
                    "depende_de": DEPENDE_DE[etapa],
                }
            )
        # Frentes: etapas liberadas e ainda não concluídas. Pode haver mais de uma ao mesmo tempo.
        frentes = [e for e in etapas if e["status"] not in (*STATUS_CONCLUIDOS, EtapaStatus.BLOQUEADA)]
        urgente = min((situacoes[e["etapa"]].status for e in frentes), key=URGENCIA.index, default=None)
        miniaturas = (producao.escolhido(video, "imagens", alvo) for alvo in producao.alvos(video, "imagens"))
        return {
            "id": video.id,
            "serie": video.serie,
            "parte": video.parte,
            "titulo": video.titulo,
            "formatos": video.formatos,
            "narrador_id": video.narrador_id,
            "arquivado": video.arquivado,
            "blocos": video.blocos,
            "etapa_atual": atual,
            "status_atual": situacoes[atual].status.value if atual else "concluido",
            "motivo_atual": situacoes[atual].motivo if atual else "",
            "status_geral": urgente.value if urgente else "concluido",
            "frentes": [
                {k: e[k] for k in ("etapa", "status", "motivo", "motor")}
                | {"rodando": self._rodando(grupos.get(video.id, {}).get(e["etapa"], []))}
                for e in frentes
            ],
            "etapas": etapas,
            "cenas": [c.model_dump() for c in video.cenas],
            "miniatura": next((m.id for m in miniaturas if m), None),
        }

    @staticmethod
    def _rodando(geracoes: list[Geracao]) -> dict[str, Any] | None:
        g = next((g for g in geracoes if g.status == GeracaoStatus.RODANDO), None)
        return {"id": g.id, "progresso_pct": g.progresso_pct} if g else None

    def _detalhe(self, video: Video) -> dict[str, Any]:
        """Visão da página do vídeo: a da lista mais todo o material."""
        ativas: dict[str, list[dict[str, Any]]] = {}
        for g in self.store.geracoes.values():
            if g.video_id == video.id and g.status in ATIVAS:
                item = {
                    "id": g.id,
                    "status": g.status.value,
                    "progresso_pct": g.progresso_pct,
                    "iniciada_em": g.iniciada_em,
                    "faltam": self._por_entregar(g),
                }
                ativas.setdefault(g.etapa, []).append(item)
        return self._visao(video, self.agora()) | {
            "apresentacao": video.apresentacao.model_dump(exclude={"musica"}),
            "visual": video.visual.model_dump(),
            "estilo_id": video.estilo_id,
            "materiais": producao.visao_materiais(video),
            "gerando": ativas,
            "conferencia_frases": conferir_frases(video),
        }

    def listar_videos(
        self,
        *,
        status: str | None = None,
        serie: str | None = None,
        etapa: str | None = None,
        busca: str | None = None,
        arquivado: bool = False,
    ) -> list[dict[str, Any]]:
        with self.store.lock:
            agora = self.agora()
            grupos = self._agrupar()
            saida = []
            for video in self.store.videos.values():
                if video.arquivado != arquivado:
                    continue
                if serie and video.serie != serie:
                    continue
                if busca and busca.lower() not in video.titulo.lower() and busca.lower() not in video.id:
                    continue
                visao = self._visao(video, agora, grupos)
                if status and status not in {visao["status_geral"], *(f["status"] for f in visao["frentes"])}:
                    continue
                if etapa and etapa not in {f["etapa"] for f in visao["frentes"]}:
                    continue
                saida.append(visao)
            return sorted(saida, key=lambda v: (v["serie"], v["parte"]))

    def detalhe(self, video_id: str) -> dict[str, Any]:
        with self.store.lock:
            return self._detalhe(self._video(video_id))

    def _video(self, video_id: str) -> Video:
        video = self.store.videos.get(video_id)
        if video is None:
            raise ErroDominio(404, f"Vídeo '{video_id}' não encontrado")
        return video

    def geracoes(self, *, ativas: bool = False) -> list[dict[str, Any]]:
        with self.store.lock:
            itens = list(self.store.geracoes.values())
            if ativas:
                itens = [g for g in itens if g.status in ATIVAS]
            return [g.model_dump(mode="json") for g in sorted(itens, key=lambda g: g.criada_em, reverse=True)]

    def fila_aprovacao(self) -> list[dict[str, Any]]:
        with self.store.lock:
            agora = self.agora()
            grupos = self._agrupar()
            fila = []
            for video in self.store.videos.values():
                if video.arquivado:
                    continue
                for etapa, situacao in self._situacoes(video, agora, grupos).items():
                    if situacao.status == EtapaStatus.AGUARDANDO:
                        fila.append(
                            {
                                "video_id": video.id,
                                "titulo": video.titulo,
                                "etapa": etapa,
                                "motivo": situacao.motivo,
                            }
                        )
            return fila

    def erros(self, *, todos: bool = False) -> list[dict[str, Any]]:
        """O que ainda precisa de ação: etapas paradas por erro ou travadas. `todos`: o histórico completo."""
        with self.store.lock:
            if todos:
                itens = [g for g in self.store.geracoes.values() if g.status == GeracaoStatus.ERRO]
                return [self._evento(g) for g in sorted(itens, key=lambda g: g.criada_em, reverse=True)]
            agora = self.agora()
            grupos = self._agrupar()
            pendentes = []
            for video in self.store.videos.values():
                if video.arquivado:
                    continue
                for etapa, situacao in self._situacoes(video, agora, grupos).items():
                    if situacao.status in (EtapaStatus.ERRO, EtapaStatus.TRAVADA):
                        ultima = grupos[video.id][etapa][0]
                        pendentes.append(self._evento(ultima) | {"erro": situacao.motivo})
            return sorted(pendentes, key=lambda g: g["criada_em"], reverse=True)

    def resumo(self) -> dict[str, int]:
        """Contadores da barra lateral. Sem leitura de hardware: é pedido a cada evento."""
        with self.store.lock:
            agora = self.agora()
            grupos = self._agrupar()
            conta = dict.fromkeys(("videos", "aguardando", "erros", "rodando", "na_fila"), 0)
            for video in self.store.videos.values():
                if video.arquivado:
                    continue
                conta["videos"] += 1
                for situacao in self._situacoes(video, agora, grupos).values():
                    conta["aguardando"] += situacao.status == EtapaStatus.AGUARDANDO
                    conta["erros"] += situacao.status in (EtapaStatus.ERRO, EtapaStatus.TRAVADA)
            for recurso in self.fila.retrato():
                conta["rodando"] += len(recurso["rodando"])
                conta["na_fila"] += len(recurso["esperando"])
            return conta

    def maquina(self) -> dict[str, Any]:
        gpu = self._gpu()
        return {"gpu": gpu.para_dict() if gpu else None, "voice_studio": self._voice_studio()}

    def estado(self) -> dict[str, Any]:
        with self.store.lock:
            agora = self.agora()
            grupos = self._agrupar()
            contagem: dict[str, int] = {}
            for video in self.store.videos.values():
                if video.arquivado:
                    continue
                status = self._visao(video, agora, grupos)["status_geral"]
                contagem[status] = contagem.get(status, 0) + 1
            ativas = [g.model_dump(mode="json") for g in self.store.geracoes.values() if g.status in ATIVAS]
        gpu = self._gpu()
        return {
            "versao": self.bus.ultimo_id,
            "gerado_em": agora,
            "videos_por_status": contagem,
            "geracoes_ativas": ativas,
            "gpu": gpu.para_dict() if gpu else None,
            "motores": {"voice_studio": self._voice_studio()},
        }

    def andamento(self) -> list[dict[str, Any]]:
        """O que cada recurso do computador está fazendo e quem vem depois, na ordem em que vai começar."""
        with self.store.lock:
            recursos = self.fila.retrato()
            for r in recursos:
                r["rodando"] = [self._resumo_geracao(g) | {"tempo_medido": self._tempo_medido(g)} for g in r["rodando"]]
                r["esperando"] = [self._resumo_geracao(g) for g in r["esperando"]]
        for r in recursos:
            # Com um trabalho nosso andando, a placa é nossa: só vale perguntar quando ele está parado na trava.
            parado = not any(g["status"] == GeracaoStatus.RODANDO for g in r["rodando"])
            r["ocupado_por"] = self._dono_placa() if r["recurso"] == PLACA and parado else None
        return recursos

    def _resumo_geracao(self, geracao_id: str) -> dict[str, Any]:
        g = self._geracao(geracao_id)
        return {
            "id": g.id,
            "video_id": g.video_id,
            "titulo": self._video(g.video_id).titulo,
            "etapa": g.etapa,
            "motor": g.motor,
            "status": g.status.value,  # "cancelada" aqui = o motor ainda está parando
            "progresso_pct": g.progresso_pct,
            "total": len(g.alvos),
            "entregues": len(g.alvos) - len(self._por_entregar(g)),
            "iniciada_em": g.iniciada_em,
        }

    def _tempo_medido(self, geracao_id: str) -> dict[str, Any] | None:
        """Quanto cada item desta etapa levou de verdade, nas últimas gerações concluídas com este motor."""
        atual = self._geracao(geracao_id)
        tempos = [
            (g.criada_em, (g.fim - g.iniciada_em) / len(g.alvos))
            for g in self.store.geracoes.values()
            if g.motor == atual.motor and g.status == GeracaoStatus.OK and g.alvos and g.fim and g.iniciada_em
        ]
        ultimos = [t for _, t in sorted(tempos)[-20:]]
        if len(ultimos) < MIN_MEDICOES:
            return None
        return {"por_item_s": round(median(ultimos), 1), "medicoes": len(ultimos)}

    def _evento(self, geracao: Geracao) -> dict[str, Any]:
        """Geração com o nome do vídeo, para avisos e listas não precisarem buscar mais nada."""
        video = self.store.videos.get(geracao.video_id)
        return geracao.model_dump(mode="json") | {"titulo": video.titulo if video else geracao.video_id}

    def _por_entregar(self, geracao: Geracao) -> list[str]:
        entregues = sum(m.geracao_id == geracao.id for m in self._video(geracao.video_id).materiais)
        return geracao.alvos[entregues:]

    # ---------- escrita ----------

    def criar_video(
        self, *, serie: str, parte: int, titulo: str, formatos: list[str], estilo_id: str | None = None
    ) -> dict[str, Any]:
        """Sem `estilo_id`, uma parte nova começa com a aparência da última parte da mesma série."""
        with self.store.lock:
            vid = id_video(serie, parte)
            if vid in self.store.videos:
                raise ErroDominio(409, f"Já existe o vídeo '{vid}'")
            video = Video(id=vid, serie=serie, parte=parte, titulo=titulo, formatos=formatos, criado_em=self.agora())
            irmaos = [v for v in self.store.videos.values() if v.serie == serie and not v.arquivado]
            if estilo_id:
                estilos.aplicar(self._estilo(estilo_id), video)
            elif irmaos:
                estilos.herdar(max(irmaos, key=lambda v: v.parte), video)
            self.store.videos[vid] = video
            self.store.salvar(video)
            self._publicar_video(vid)
            return self._visao(video, self.agora())

    def atualizar_video(self, video_id: str, **campos: Any) -> dict[str, Any]:
        with self.store.lock:
            video = self._video(video_id)
            if campos.get("narrador_id") != video.narrador_id:
                self._validar_voz(campos.get("narrador_id"))
            apresentacao = campos.pop("apresentacao", None)
            if apresentacao:
                video.apresentacao = Apresentacao(**(video.apresentacao.model_dump() | apresentacao))
            for chave, valor in campos.items():
                if valor is not None:
                    setattr(video, chave, valor)
            self.store.salvar(video)
            self._publicar_video(video_id)
            return self._detalhe(video)

    # ---------- estilos ----------

    def _estilo(self, estilo_id: str) -> Estilo:
        pronto = next((e for e in estilos.PRONTOS if e.id == estilo_id), None)
        achado = pronto or self.store.estilos.get(estilo_id)
        if achado is None:
            raise ErroDominio(404, "Estilo não encontrado")
        return achado

    def listar_estilos(self) -> list[dict[str, Any]]:
        with self.store.lock:
            prontos = {e.id for e in estilos.PRONTOS}
            saida = []
            for e in (*estilos.PRONTOS, *sorted(self.store.estilos.values(), key=lambda e: e.criado_em)):
                usam = [v for v in self.store.videos.values() if v.estilo_id == e.id and not v.arquivado]
                saida.append(
                    e.model_dump()
                    | {
                        "pronto": e.id in prontos,
                        "em_uso": len(usam),
                        "diferentes": [v.id for v in usam if not estilos.em_dia(e, v)],
                    }
                )
            return saida

    def salvar_estilo(self, estilo_id: str | None, **campos: Any) -> dict[str, Any]:
        """Cria (sem id) ou altera. Os vídeos que já usam o modelo só mudam quando ele for aplicado de novo."""
        with self.store.lock:
            antes = self._estilo_editavel(estilo_id) if estilo_id else None
            campos["nome"] = campos["nome"].strip()
            outros = [e for e in (*estilos.PRONTOS, *self.store.estilos.values()) if e.id != estilo_id]
            if campos["nome"].casefold() in {e.nome.casefold() for e in outros}:
                raise ErroDominio(409, f"Já existe um estilo chamado “{campos['nome']}”")
            if antes is None or campos.get("narrador_id") != antes.narrador_id:
                self._validar_voz(campos.get("narrador_id"))
            estilo = Estilo(
                id=antes.id if antes else uuid.uuid4().hex[:12],
                criado_em=antes.criado_em if antes else self.agora(),
                **campos,
            )
            self.store.estilos[estilo.id] = estilo
            self.store.salvar(estilo)
            self.bus.publicar("estilo.atualizado", {"id": estilo.id})
            return estilo.model_dump()

    def apagar_estilo(self, estilo_id: str) -> None:
        """Apaga só o modelo: os vídeos guardam a própria cópia do visual."""
        with self.store.lock:
            self._estilo_editavel(estilo_id)
            self.store.apagar_estilo(estilo_id)
            self.bus.publicar("estilo.atualizado", {"id": estilo_id})

    def _estilo_editavel(self, estilo_id: str) -> Estilo:
        estilo = self._estilo(estilo_id)
        if estilo_id not in self.store.estilos:
            raise ErroDominio(409, "Este estilo já vem pronto. Duplique para alterar")
        return estilo

    def aplicar_estilo(self, estilo_id: str, video_ids: list[str]) -> dict[str, Any]:
        """Nada é refeito nem reaberto sozinho: os avisos dizem o que ficou com a aparência anterior."""
        with self.store.lock:
            estilo = self._estilo(estilo_id)
            videos = [self._video(v) for v in dict.fromkeys(video_ids)]  # confere todos antes de mudar o primeiro
            avisos = []
            for video in videos:
                antes = producao.desatualizadas(video)
                estilos.aplicar(estilo, video)
                velhas = producao.desatualizadas(video) - antes
                if nomes := [NOME_ETAPA[e] for e in ETAPAS if e in velhas]:
                    fechadas = [NOME_ETAPA[e] for e in ETAPAS if e in velhas and concluida(video, e)]
                    texto = f"{video.titulo}: feito com a aparência anterior: {', '.join(nomes)}"
                    avisos.append(texto + (f". Para refazer, reabra {fechadas[0]}" if fechadas else ""))
            self.store.salvar(*videos)
            for video in videos:
                self._publicar_video(video.id)
            return {"aplicados": [v.id for v in videos], "avisos": avisos}

    def fazer_amostra(self, visual: Visual) -> str:
        with self.store.lock:  # só para escolher a imagem: o render é demorado e fica fora da trava
            imagem = self._imagem_de_exemplo()
        try:
            return self.amostras.fazer(visual, imagem)
        except ErroAmostra as exc:
            raise ErroDominio(502, str(exc)) from exc

    def _imagem_de_exemplo(self) -> Path | None:
        """A primeira imagem do vídeo mais antigo: a mesma em todas as amostras, para comparar só o estilo."""
        for video in sorted(self.store.videos.values(), key=lambda v: v.criado_em):
            for alvo in producao.alvos(video, "imagens"):
                material = producao.escolhido(video, "imagens", alvo)
                if material and (arquivo := self.pasta_audio / material.caminho).is_file():
                    return arquivo.resolve()
        return None

    @staticmethod
    def _validar_voz(voz: str | None) -> None:
        if voz and voz.endswith(".json") and voz not in {n["id"] for n in narradores()}:
            raise ErroDominio(400, f"Voz '{voz}' não existe no pipeline")

    # ---------- produção ----------

    def gerar(
        self, video_id: str, etapa: str, *, itens: list[str] | None = None, variacoes: int = 1
    ) -> Geracao:
        """Gera os alvos pedidos. Sem `itens`: só o que falta; se nada falta, uma nova tomada de todos."""
        with self.store.lock:
            video = self._video(video_id)
            self._validar_etapa(etapa)
            if self._motor_da_etapa(etapa) is None:
                raise ErroDominio(400, f"A etapa '{etapa}' não tem geração automática")
            situacao = self._situacoes(video, self.agora())[etapa]
            if situacao.status == EtapaStatus.BLOQUEADA:
                raise ErroDominio(409, situacao.motivo)
            if situacao.status in STATUS_CONCLUIDOS:
                raise ErroDominio(409, "Etapa já foi aprovada ou pulada. Reabra a etapa para refazer")
            if situacao.status in (EtapaStatus.GERANDO, EtapaStatus.NA_FILA):
                if not itens:
                    raise ErroDominio(409, "Já existe uma geração ativa nesta etapa")
                a_caminho = {
                    alvo
                    for g in self._geracoes_da_etapa(video_id, etapa)
                    if g.status in ATIVAS
                    for alvo in self._por_entregar(g)
                }
                if a_caminho.intersection(itens):
                    raise ErroDominio(409, "Este item já está sendo gerado ou na fila")

            trabalhos = self._trabalhos(video, etapa, itens, variacoes)
            if etapa == "montagem":
                try:
                    planejar(video, self.pasta_audio)
                except ErroMontagem as exc:
                    raise ErroDominio(409, str(exc)) from exc

            if situacao.status == EtapaStatus.TRAVADA:
                self._cancelar_ativas(video_id, etapa)  # "Repetir" nunca deixa duas gerações na mesma etapa

            agora = self.agora()
            geracao = Geracao(
                id=uuid.uuid4().hex[:12],
                video_id=video_id,
                etapa=etapa,
                motor=MOTOR_DA_ETAPA[etapa],
                status=GeracaoStatus.NA_FILA,
                criada_em=agora,
                heartbeat=agora,
                alvos=[t.alvo for t in trabalhos],
            )
            self.store.geracoes[geracao.id] = geracao
            self.store.salvar(geracao)
            self.bus.publicar("geracao.criada", self._evento(geracao))
            self._enfileirar(video, geracao, trabalhos)
            self._publicar_video(video_id)
            return geracao

    def _enfileirar(self, video: Video, geracao: Geracao, trabalhos: list[Trabalho]) -> None:
        motor = self.motores.get(geracao.motor)
        if motor is None:
            self.concluir_geracao(geracao.id, erro=f"Motor '{geracao.motor}' não registrado")
            return
        contexto = self._contexto(video, geracao, trabalhos)
        self.fila.entrar(Pedido(gid=geracao.id, motor_nome=geracao.motor, motor=motor, contexto=contexto))

    def _marcar_inicio(self, geracao_id: str) -> None:
        geracao = self._geracao(geracao_id)
        geracao.iniciada_em = geracao.heartbeat = self.agora()
        self.store.salvar(geracao)
        self._publicar_video(geracao.video_id)

    def produzir(self, video_ids: list[str]) -> dict[str, Any]:
        """Põe na fila tudo o que já pode ser gerado nos vídeos pedidos, sem passar por cima de aprovação."""
        iniciadas, avisos = [], []
        for video_id in dict.fromkeys(video_ids):
            with self.store.lock:
                feitas, notas = self._iniciar_possiveis(self._video(video_id), ETAPAS)
            iniciadas += feitas
            avisos += [f"{video_id}: {n}" for n in notas]
        return {"iniciadas": iniciadas, "avisos": avisos}

    def _iniciar_possiveis(self, video: Video, etapas: Iterable[str]) -> tuple[list[dict[str, str]], list[str]]:
        iniciadas, avisos = [], []
        for etapa, situacao in self._situacoes(video, self.agora()).items():
            if etapa not in etapas or situacao.status not in (EtapaStatus.PRONTA, EtapaStatus.ERRO):
                continue
            if self._motor_da_etapa(etapa) is None:
                continue
            try:
                geracao = self.gerar(video.id, etapa)
            except ErroDominio as exc:
                avisos.append(f"{NOME_ETAPA[etapa]}: {exc.mensagem}")
                continue
            if geracao.status == GeracaoStatus.ERRO:
                avisos.append(f"{NOME_ETAPA[etapa]}: {geracao.erro}")
            else:
                iniciadas.append({"video_id": video.id, "etapa": etapa})
        return iniciadas, avisos

    def priorizar(self, geracao_id: str) -> None:
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if not self.fila.priorizar(geracao_id):
                raise ErroDominio(409, "Esta geração não está mais esperando na fila")
            self._publicar_video(geracao.video_id)

    def retomar_fila(self) -> None:
        """No início do backend: encerra o que parou no meio e devolve à fila o que só esperava a vez."""
        self.encerrar_interrompidas()
        with self.store.lock:
            esperando = [g for g in self.store.geracoes.values() if g.status in ATIVAS and not self.fila.posicao(g.id)]
            for geracao in sorted(esperando, key=lambda g: g.criada_em):
                try:
                    video = self._video(geracao.video_id)
                    unicos = list(dict.fromkeys(geracao.alvos))
                    variacoes = len(geracao.alvos) // max(1, len(unicos))
                    # Um item removido depois do pedido não pode derrubar os outros.
                    vivos = [a for a in unicos if a in producao.alvos(video, geracao.etapa)]
                    if unicos and not vivos:
                        raise ErroDominio(409, "Os itens deste pedido não existem mais")
                    trabalhos = self._trabalhos(video, geracao.etapa, vivos or None, variacoes)
                except ErroDominio as exc:
                    self.concluir_geracao(geracao.id, erro=exc.mensagem)
                    continue
                geracao.alvos = [t.alvo for t in trabalhos]
                geracao.heartbeat = self.agora()
                self._enfileirar(video, geracao, trabalhos)

    def encerrar_interrompidas(self) -> int:
        """No início do backend, nenhum motor está trabalhando: o que já tinha começado foi interrompido."""
        with self.store.lock:
            ativas = [
                g
                for g in self.store.geracoes.values()
                if g.status in ATIVAS and (g.iniciada_em is not None or g.status == GeracaoStatus.RODANDO)
            ]
            for geracao in ativas:
                geracao.status = GeracaoStatus.ERRO
                geracao.erro = "O painel foi reiniciado durante a geração. Use Repetir."
                geracao.fim = self.agora()
            if ativas:
                self.store.salvar()
            return len(ativas)

    def _cancelar_ativas(self, video_id: str, etapa: str) -> None:
        for geracao in self._geracoes_da_etapa(video_id, etapa):
            if geracao.status in ATIVAS:
                geracao.status = GeracaoStatus.CANCELADA
                geracao.fim = self.agora()
                self.store.salvar(geracao)
                self.fila.sair(geracao.id)
                self.bus.publicar("geracao.fim", self._evento(geracao))

    def registrar_sinal(self, geracao_id: str) -> None:
        """Sinal de vida do motor. Fica só em memória: não vale uma gravação em disco a cada pulso."""
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if geracao.status in ATIVAS:
                geracao.heartbeat = self.agora()

    def registrar_progresso(self, geracao_id: str, pct: float) -> Geracao:
        """Chamado pelo motor. Atualiza progresso e heartbeat."""
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if geracao.status not in ATIVAS:
                raise ErroDominio(409, "Geração não está ativa")
            comecou = geracao.status != GeracaoStatus.RODANDO
            geracao.status = GeracaoStatus.RODANDO
            geracao.progresso_pct = max(0.0, min(100.0, pct))
            geracao.heartbeat = self.agora()
            self.store.salvar(geracao)
            # A tela aplica o avanço direto; só uma mudança de situação pede nova leitura.
            avanco = {
                "id": geracao.id,
                "video_id": geracao.video_id,
                "etapa": geracao.etapa,
                "pct": geracao.progresso_pct,
                "total": len(geracao.alvos),
                "entregues": len(geracao.alvos) - len(self._por_entregar(geracao)),
            }
            self.bus.publicar("geracao.progresso", avanco)
            if comecou:
                self._publicar_video(geracao.video_id)
            return geracao

    def registrar_material(
        self, geracao_id: str, alvo: str, arquivo: str, *, origem: str | None = None, meta: dict[str, Any] | None = None
    ) -> Material:
        """Uma tomada ficou pronta. A nova passa a valer; as anteriores continuam disponíveis para escolha."""
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if geracao.status not in ATIVAS:
                raise ErroDominio(409, "Geração não está ativa")
            video = self._video(geracao.video_id)
            ultima = max((m.criado_em for m in video.materiais), default=0.0)
            material = Material(
                id=uuid.uuid4().hex[:12],
                etapa=geracao.etapa,
                alvo=alvo,
                caminho=self._relativo(arquivo),
                criado_em=max(self.agora(), ultima + 0.001),  # ordem garantida mesmo com o relógio parado
                geracao_id=geracao.id,
                origem=origem,
                meta=meta or {},
            )
            video.materiais.append(material)
            video.escolhas.pop(f"{geracao.etapa}:{alvo}", None)
            self.store.salvar(video)
            self._publicar_video(video.id)
            return material

    def escolher(self, video_id: str, etapa: str, alvo: str, material_id: str) -> dict[str, Any]:
        with self.store.lock:
            video = self._video(video_id)
            self._validar_etapa(etapa)
            registro = video.etapas.get(etapa)
            if registro and (registro.aprovada_em is not None or registro.pulada):
                raise ErroDominio(409, "Etapa já aprovada. Reabra a etapa para trocar")
            if alvo not in producao.alvos(video, etapa):
                raise ErroDominio(404, "Item não encontrado nesta etapa")
            if material_id not in {m.id for m in producao.tomadas(video, etapa, alvo)}:
                raise ErroDominio(404, "Esta tomada não é deste item")
            video.escolhas[f"{etapa}:{alvo}"] = material_id
            self.store.salvar(video)
            self._publicar_video(video_id)
            return self._detalhe(video)

    def reabrir(self, video_id: str, etapa: str) -> dict[str, Any]:
        """Desfaz a aprovação da etapa e das seguintes. Nenhum arquivo é apagado: o que não mudou é só aprovar."""
        with self.store.lock:
            video = self._video(video_id)
            self._validar_etapa(etapa)
            registro = video.etapas.get(etapa)
            if registro is None or not (registro.aprovada_em is not None or registro.pulada):
                raise ErroDominio(409, "A etapa não está aprovada nem pulada")
            seguintes = [etapa, *dependentes(etapa)]
            if any(g.status in ATIVAS for e in seguintes for g in self._geracoes_da_etapa(video_id, e)):
                raise ErroDominio(409, "Há uma geração em andamento numa etapa que depende desta. Cancele antes")
            for e in seguintes:
                if e == etapa or not (e in video.etapas and video.etapas[e].pulada):
                    video.etapas.pop(e, None)
            self.store.salvar(video)
            self._publicar_video(video_id)
            return self._detalhe(video)

    def narradores(self) -> list[dict[str, Any]]:
        return narradores()

    def series_do_pipeline(self) -> list[dict[str, Any]]:
        with self.store.lock:
            existentes = set(self.store.videos)
        return importacao.listar(existentes)

    def importar_serie(self, serie: str) -> dict[str, Any]:
        """Importa as partes que ainda não estão no painel. Nunca mexe em vídeo existente."""
        achada = next((s for s in self.series_do_pipeline() if s["serie"] == serie), None)
        if achada is None:
            raise ErroDominio(404, f"Série '{serie}' não encontrada no pipeline")
        importados, avisos = [], []
        for parte in achada["partes"]:
            if parte in achada["importadas"]:
                continue
            try:  # a cópia é demorada: fica fora da trava dos dados
                video, notas = importacao.importar(serie, parte, self.pasta_audio, self.agora())
            except (OSError, ValueError, KeyError, RuntimeError) as exc:
                avisos.append(f"Parte {parte} não importada: {exc}")
                continue
            with self.store.lock:
                if video.id in self.store.videos:
                    continue
                self.store.videos[video.id] = video
                self.store.salvar(video)
                self._publicar_video(video.id)
            importados.append(video.id)
            avisos += [f"Parte {parte}: {n}" for n in notas]
        return {"importados": importados, "avisos": avisos}

    def arquivo_do_material(self, material_id: str) -> Path:
        with self.store.lock:
            for video in self.store.videos.values():
                for material in video.materiais:
                    if material.id == material_id:
                        return self._arquivo(material.caminho)
        raise ErroDominio(404, "Arquivo não encontrado")

    def concluir_geracao(
        self, geracao_id: str, *, erro: str | None = None, arquivos: list[str] | None = None
    ) -> Geracao:
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if geracao.status not in ATIVAS:
                raise ErroDominio(409, "Geração não está ativa")
            geracao.fim = self.agora()
            if erro:
                geracao.status = GeracaoStatus.ERRO
                geracao.erro = erro
                geracao.arquivos = []
            else:
                geracao.status = GeracaoStatus.OK
                geracao.progresso_pct = 100.0
                geracao.arquivos = [self._relativo(a) for a in (arquivos or [])]
                self._registrar_nao_entregues(geracao)
            self.store.salvar(geracao, self._video(geracao.video_id))
            self.fila.sair(geracao.id)
            evento = "erro.novo" if erro else "geracao.fim"
            self.bus.publicar(evento, self._evento(geracao))
            self._publicar_video(geracao.video_id)
            return geracao

    def cancelar_geracao(self, geracao_id: str) -> Geracao:
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if geracao.status not in ATIVAS:
                raise ErroDominio(409, "Só é possível cancelar gerações ativas")
            geracao.status = GeracaoStatus.CANCELADA
            geracao.fim = self.agora()
            self.store.salvar(geracao)
            self.fila.sair(geracao.id)
            self.bus.publicar("geracao.fim", self._evento(geracao))
            self._publicar_video(geracao.video_id)
            return geracao

    def aprovar(self, video_id: str, etapa: str, *, continuar: bool = False) -> dict[str, Any]:
        """`continuar`: já põe na fila as etapas que esta aprovação liberou."""
        with self.store.lock:
            video = self._video(video_id)
            self._validar_etapa(etapa)
            situacao = self._situacoes(video, self.agora())[etapa]
            aprovavel = situacao.status == EtapaStatus.AGUARDANDO or (
                situacao.status == EtapaStatus.PRONTA and self._motor_da_etapa(etapa) is None
            )
            if not aprovavel:
                raise ErroDominio(409, f"Não é possível aprovar agora (situação: {situacao.status.value})")
            if etapa == "roteiro" and not video.blocos:
                raise ErroDominio(409, "Escreva o texto da narração antes de aprovar o roteiro")
            registro = video.etapas.get(etapa, EtapaRegistro())
            registro.aprovada_em = self.agora()
            video.etapas[etapa] = registro
            return self._depois_de_concluir(video, etapa, continuar)

    def _depois_de_concluir(self, video: Video, etapa: str, continuar: bool) -> dict[str, Any]:
        self.store.salvar(video)
        liberadas = [e for e in ETAPAS if etapa in DEPENDE_DE[e] and not dependencias_em_aberto(video, e)]
        iniciadas, avisos = self._iniciar_possiveis(video, liberadas) if continuar else ([], [])
        self._publicar_video(video.id)
        visao = self._visao(video, self.agora())
        abertas = [f["etapa"] for f in visao["frentes"]]
        # A tela acompanha o ramo em que o João estava (narração -> legendas), não a primeira etapa aberta.
        proxima = next((e for e in liberadas if e in abertas), visao["etapa_atual"])
        return visao | {"proxima": proxima, "iniciadas": iniciadas, "avisos": avisos}

    def pular(self, video_id: str, etapa: str, *, continuar: bool = False) -> dict[str, Any]:
        with self.store.lock:
            video = self._video(video_id)
            self._validar_etapa(etapa)
            if etapa not in ETAPAS_OPCIONAIS:
                raise ErroDominio(409, f"A etapa '{etapa}' não pode ser pulada")
            video.etapas[etapa] = EtapaRegistro(pulada=True)
            return self._depois_de_concluir(video, etapa, continuar)

    # ---------- auxiliares ----------

    def arquivo_da_geracao(self, geracao_id: str, indice: int) -> Path:
        """Caminho absoluto de um arquivo de uma geração concluída. Não sai da pasta de áudio."""
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if geracao.status != GeracaoStatus.OK:
                raise ErroDominio(409, "A geração não concluiu com sucesso")
            if not 0 <= indice < len(geracao.arquivos):
                raise ErroDominio(404, "Arquivo não encontrado nesta geração")
            return self._arquivo(geracao.arquivos[indice])

    def _arquivo(self, caminho: str) -> Path:
        """Caminho absoluto, só se estiver dentro da pasta de arquivos do painel."""
        base = self.pasta_audio.resolve()
        alvo = (base / caminho).resolve()
        if base not in alvo.parents or not alvo.is_file():
            raise ErroDominio(404, "Arquivo não encontrado")
        return alvo

    def _registrar_nao_entregues(self, geracao: Geracao) -> None:
        """Motor que só devolve a lista no final: cada arquivo vira a tomada do alvo na mesma posição."""
        video = self._video(geracao.video_id)
        ja = {m.caminho for m in video.materiais if m.geracao_id == geracao.id}
        for alvo, caminho in zip(geracao.alvos, geracao.arquivos, strict=False):
            if caminho in ja:
                continue
            ultima = max((m.criado_em for m in video.materiais), default=0.0)
            video.materiais.append(
                Material(
                    id=uuid.uuid4().hex[:12],
                    etapa=geracao.etapa,
                    alvo=alvo,
                    caminho=caminho,
                    criado_em=max(self.agora(), ultima + 0.001),
                    geracao_id=geracao.id,
                    origem=producao.origem(video, geracao.etapa, alvo),
                )
            )
            video.escolhas.pop(f"{geracao.etapa}:{alvo}", None)

    def _trabalhos(self, video: Video, etapa: str, itens: list[str] | None, variacoes: int) -> list[Trabalho]:
        alvos = producao.alvos(video, etapa)
        if not alvos:
            if etapa in SEM_ALVO:
                raise ErroDominio(409, SEM_ALVO[etapa])
            return []  # etapa de texto: o motor decide o que produzir
        if itens and (estranhos := set(itens) - set(alvos)):
            raise ErroDominio(400, f"Item inexistente nesta etapa: {', '.join(sorted(estranhos))}")
        escolhidos = [a for a in alvos if a in itens] if itens else (producao.pendentes(video, etapa) or alvos)
        trabalhos = []
        for alvo in escolhidos:
            n = producao.numero(video, etapa, alvo)
            entrada = self._entrada(video, etapa, alvo, n)
            feitas = len(producao.tomadas(video, etapa, alvo))
            for k in range(feitas, feitas + (variacoes if etapa in ("imagens", "animacao", "narracao") else 1)):
                # Cada tomada usa outra semente: repetir a mesma devolveria o mesmo resultado.
                base = 0 if etapa == "narracao" and k == 0 else 7000 + n + k * PASSO_SEMENTE
                texto = producao.texto_do_alvo(video, etapa, alvo)
                trabalhos.append(Trabalho(alvo=alvo, n=n, texto=texto, semente=base, entrada=entrada))
        return trabalhos

    def _entrada(self, video: Video, etapa: str, alvo: str, n: int) -> str | None:
        origem = ENTRADA_DA_ETAPA.get(etapa)
        if origem is None:
            return None
        material = producao.escolhido(video, origem, video.formatos[0] if etapa == "capa" else alvo)
        if material is None:
            falta = {"legendas": f"o áudio do bloco {n}", "animacao": f"a imagem da cena {n}"}
            raise ErroDominio(409, f"Falta {falta.get(etapa, 'o vídeo montado')}")
        return str(self._arquivo(material.caminho))

    def _contexto(self, video: Video, geracao: Geracao, trabalhos: list[Trabalho]) -> ContextoGeracao:
        gid = geracao.id
        # A origem é a do momento do pedido: se o texto mudar durante a geração, a tomada nasce desatualizada.
        origens = {t.alvo: producao.origem(video, geracao.etapa, t.alvo) for t in trabalhos}

        def entregar(trabalho: Trabalho, arquivo: str, meta: dict[str, Any]) -> None:
            origem = origens.get(trabalho.alvo)
            self._seguro(lambda: self.registrar_material(gid, trabalho.alvo, arquivo, origem=origem, meta=meta))

        def progresso(pct: float) -> None:
            self._seguro(lambda: self.registrar_progresso(gid, pct))

        def concluir(erro: str | None, arquivos: list[str]) -> None:
            self._seguro(lambda: self.concluir_geracao(gid, erro=erro, arquivos=arquivos))

        def cancelado() -> bool:
            atual = self.store.geracoes.get(gid)
            return atual is None or atual.status == GeracaoStatus.CANCELADA

        pasta = self.pasta_audio / video.serie / f"p{video.parte}" / geracao.etapa / gid
        return ContextoGeracao(
            textos=[t.texto for t in trabalhos],
            narrador_id=video.narrador_id,
            pasta_saida=pasta,
            progresso=progresso,
            concluir=concluir,
            cancelado=cancelado,
            entradas=[t.entrada for t in trabalhos if t.entrada],
            sinal=lambda: self._seguro(lambda: self.registrar_sinal(gid)),
            trabalhos=trabalhos,
            entregar=entregar,
            video=video.model_copy(deep=True),
            base=self.pasta_audio,
            formato="h" if video.formatos == ["16:9"] else "v",
        )

    def definir_cenas(self, video_id: str, cenas: list[Cena]) -> dict[str, Any]:
        with self.store.lock:
            video = self._video(video_id)
            numeros = [c.n for c in cenas]
            if len(set(numeros)) != len(numeros):
                raise ErroDominio(400, "Números de cena repetidos")
            ids = [c.id for c in cenas if c.id]
            if len(set(ids)) != len(ids):
                raise ErroDominio(400, "Cena repetida na lista")
            for cena in cenas:
                cena.id = cena.id or uuid.uuid4().hex[:8]
            video.cenas = sorted(cenas, key=lambda c: c.n)
            self.store.salvar(video)
            self._publicar_video(video_id)
            return self._detalhe(video)

    def _relativo(self, caminho: str) -> str:
        return Path(caminho).resolve().relative_to(self.pasta_audio.resolve()).as_posix()

    @staticmethod
    def _seguro(acao: Callable[[], Any]) -> None:
        """Callbacks vindos de threads de motor: se a geração já não estiver ativa, ignora."""
        try:
            acao()
        except ErroDominio:
            pass

    def _validar_etapa(self, etapa: str) -> None:
        if etapa not in ETAPAS:
            raise ErroDominio(400, f"Etapa inválida: '{etapa}'")

    def _geracao(self, geracao_id: str) -> Geracao:
        geracao = self.store.geracoes.get(geracao_id)
        if geracao is None:
            raise ErroDominio(404, f"Geração '{geracao_id}' não encontrada")
        return geracao

    def _publicar_video(self, video_id: str) -> None:
        self.bus.publicar("video.atualizado", {"id": video_id})
