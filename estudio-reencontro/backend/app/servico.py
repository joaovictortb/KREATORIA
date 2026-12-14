"""Regras de negócio do estúdio. Único ponto que muda o estado persistido."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from .armazenamento import Armazenamento
from .config import DADOS, TRAVA_GPU
from .contexto import ContextoGeracao
from .dominio import (
    ATIVAS,
    ETAPAS,
    ETAPAS_COM_VERSAO_MANUAL,
    ETAPAS_OPCIONAIS,
    MOTOR_DA_ETAPA,
    Cena,
    EtapaRegistro,
    EtapaStatus,
    Geracao,
    GeracaoStatus,
    Situacao,
    Video,
    anterior_concluida,
    derivar_situacao,
    id_video,
)
from .eventos import Barramento
from .motor_flux import MotorFlux, ProcessoResidente
from .motor_legenda import MotorWhisper
from .motor_voz import MotorVoxCPM2
from .motores import GpuLeitura, ler_gpu, voice_studio_ativo
from .trava_gpu import TravaGpu

STATUS_CONCLUIDOS = frozenset({EtapaStatus.APROVADA, EtapaStatus.PULADA})
PASTA_AUDIO_PADRAO = DADOS.parent / "audio"
# Etapa que consome arquivos de outra etapa. Legendas leem os WAVs da narração.
ENTRADA_DA_ETAPA = {"legendas": "narracao"}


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
    motores["voxcpm2"] = MotorVoxCPM2(trava=trava, liberar_memoria=residente.encerrar)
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
    ) -> None:
        self.store = store
        self.bus = bus
        self.motores = motores if motores is not None else motores_padrao()
        self.agora = relogio
        self._gpu = gpu
        self._voice_studio = voice_studio
        self.pasta_audio = pasta_audio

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

    def _situacoes(self, video: Video, agora: float) -> dict[str, Situacao]:
        situacoes: dict[str, Situacao] = {}
        for etapa in ETAPAS:
            situacoes[etapa] = derivar_situacao(
                registro=video.etapas.get(etapa, EtapaRegistro()),
                anterior_ok=anterior_concluida(video, etapa),
                # Etapa manual: uma falha antiga de motor não pode impedir a aprovação.
                geracoes=self._geracoes_da_etapa(video.id, etapa) if self._motor_da_etapa(etapa) else [],
                cenas=video.cenas,
                agora=agora,
            )
        return situacoes

    def _etapa_atual(self, situacoes: dict[str, Situacao]) -> str | None:
        for etapa in ETAPAS:
            if situacoes[etapa].status not in STATUS_CONCLUIDOS:
                return etapa
        return None

    def _visao(self, video: Video, agora: float) -> dict[str, Any]:
        situacoes = self._situacoes(video, agora)
        atual = self._etapa_atual(situacoes)
        etapas = []
        for etapa in ETAPAS:
            s = situacoes[etapa]
            ultima = self._geracoes_da_etapa(video.id, etapa)
            etapas.append(
                {
                    "etapa": etapa,
                    "status": s.status.value,
                    "motivo": s.motivo,
                    "acao": s.acao,
                    "motor": self._motor_da_etapa(etapa),
                    "ultima_geracao_id": ultima[0].id if ultima else None,
                    "opcional": etapa in ETAPAS_OPCIONAIS,
                }
            )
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
            "etapas": etapas,
            "cenas": [c.model_dump() for c in video.cenas],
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
            saida = []
            for video in self.store.videos.values():
                if video.arquivado != arquivado:
                    continue
                if serie and video.serie != serie:
                    continue
                if busca and busca.lower() not in video.titulo.lower() and busca.lower() not in video.id:
                    continue
                visao = self._visao(video, agora)
                if status and visao["status_atual"] != status:
                    continue
                if etapa and visao["etapa_atual"] != etapa:
                    continue
                saida.append(visao)
            return sorted(saida, key=lambda v: (v["serie"], v["parte"]))

    def detalhe(self, video_id: str) -> dict[str, Any]:
        with self.store.lock:
            return self._visao(self._video(video_id), self.agora())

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
            fila = []
            for video in self.store.videos.values():
                if video.arquivado:
                    continue
                visao = self._visao(video, agora)
                if visao["status_atual"] == EtapaStatus.AGUARDANDO.value:
                    fila.append(
                        {
                            "video_id": video.id,
                            "titulo": video.titulo,
                            "etapa": visao["etapa_atual"],
                            "motivo": visao["motivo_atual"],
                        }
                    )
            return fila

    def erros(self) -> list[dict[str, Any]]:
        with self.store.lock:
            itens = [g for g in self.store.geracoes.values() if g.status == GeracaoStatus.ERRO]
            return [g.model_dump(mode="json") for g in sorted(itens, key=lambda g: g.criada_em, reverse=True)]

    def estado(self) -> dict[str, Any]:
        with self.store.lock:
            agora = self.agora()
            contagem: dict[str, int] = {}
            for video in self.store.videos.values():
                if video.arquivado:
                    continue
                status = self._visao(video, agora)["status_atual"]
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

    # ---------- escrita ----------

    def criar_video(self, *, serie: str, parte: int, titulo: str, formatos: list[str]) -> dict[str, Any]:
        with self.store.lock:
            vid = id_video(serie, parte)
            if vid in self.store.videos:
                raise ErroDominio(409, f"Já existe o vídeo '{vid}'")
            video = Video(id=vid, serie=serie, parte=parte, titulo=titulo, formatos=formatos, criado_em=self.agora())
            self.store.videos[vid] = video
            self.store.salvar()
            self._publicar_video(vid)
            return self._visao(video, self.agora())

    def atualizar_video(self, video_id: str, **campos: Any) -> dict[str, Any]:
        with self.store.lock:
            video = self._video(video_id)
            for chave, valor in campos.items():
                if valor is not None:
                    setattr(video, chave, valor)
            self.store.salvar()
            self._publicar_video(video_id)
            return self._visao(video, self.agora())

    def gerar(self, video_id: str, etapa: str) -> Geracao:
        with self.store.lock:
            video = self._video(video_id)
            self._validar_etapa(etapa)
            if self._motor_da_etapa(etapa) is None:
                raise ErroDominio(400, f"A etapa '{etapa}' não tem geração automática")
            situacao = self._situacoes(video, self.agora())[etapa]
            if situacao.status == EtapaStatus.BLOQUEADA:
                raise ErroDominio(409, situacao.motivo)
            if situacao.status in STATUS_CONCLUIDOS:
                raise ErroDominio(409, "Etapa já foi aprovada ou pulada")
            if situacao.status in (EtapaStatus.GERANDO, EtapaStatus.NA_FILA):
                raise ErroDominio(409, "Já existe uma geração ativa nesta etapa")

            if etapa == "narracao" and not video.blocos:
                raise ErroDominio(409, "Sem texto de narração: informe os blocos antes de gerar")
            if etapa == "imagens" and not any(c.prompt.strip() for c in video.cenas):
                raise ErroDominio(409, "Sem cenas com prompt de imagem: cadastre as cenas antes de gerar")
            if etapa == "legendas" and not self._entradas_da_etapa(video.id, etapa):
                raise ErroDominio(409, "Sem áudio de narração concluído para legendar")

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
            )
            self.store.geracoes[geracao.id] = geracao
            motor = self.motores.get(geracao.motor)
            try:
                if motor is None:
                    raise RuntimeError(f"Motor '{geracao.motor}' não registrado")
                motor.iniciar(self._contexto(video, geracao))
            except Exception as exc:  # noqa: BLE001 - o motor não pôde começar: registra o erro, não derruba a API
                geracao.status = GeracaoStatus.ERRO
                geracao.erro = str(exc)
                geracao.fim = self.agora()
            self.store.salvar()
            self.bus.publicar("geracao.criada", geracao.model_dump(mode="json"))
            if geracao.status == GeracaoStatus.ERRO:
                self.bus.publicar("erro.novo", geracao.model_dump(mode="json"))
            self._publicar_video(video_id)
            return geracao

    def encerrar_interrompidas(self) -> int:
        """No início do backend, nenhum motor está trabalhando: o que consta como ativo foi interrompido."""
        with self.store.lock:
            ativas = [g for g in self.store.geracoes.values() if g.status in ATIVAS]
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
                self.bus.publicar("geracao.fim", geracao.model_dump(mode="json"))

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
            geracao.status = GeracaoStatus.RODANDO
            geracao.progresso_pct = max(0.0, min(100.0, pct))
            geracao.heartbeat = self.agora()
            self.store.salvar()
            self.bus.publicar("geracao.progresso", {"id": geracao.id, "pct": geracao.progresso_pct})
            return geracao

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
            self.store.salvar()
            evento = "erro.novo" if erro else "geracao.fim"
            self.bus.publicar(evento, geracao.model_dump(mode="json"))
            self._publicar_video(geracao.video_id)
            return geracao

    def cancelar_geracao(self, geracao_id: str) -> Geracao:
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if geracao.status not in ATIVAS:
                raise ErroDominio(409, "Só é possível cancelar gerações ativas")
            geracao.status = GeracaoStatus.CANCELADA
            geracao.fim = self.agora()
            self.store.salvar()
            self.bus.publicar("geracao.fim", geracao.model_dump(mode="json"))
            self._publicar_video(geracao.video_id)
            return geracao

    def aprovar(self, video_id: str, etapa: str) -> dict[str, Any]:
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
            self.store.salvar()
            self._publicar_video(video_id)
            return self._visao(video, self.agora())

    def pular(self, video_id: str, etapa: str) -> dict[str, Any]:
        with self.store.lock:
            video = self._video(video_id)
            self._validar_etapa(etapa)
            if etapa not in ETAPAS_OPCIONAIS:
                raise ErroDominio(409, f"A etapa '{etapa}' não pode ser pulada")
            video.etapas[etapa] = EtapaRegistro(pulada=True)
            self.store.salvar()
            self._publicar_video(video_id)
            return self._visao(video, self.agora())

    # ---------- auxiliares ----------

    def arquivo_da_geracao(self, geracao_id: str, indice: int) -> Path:
        """Caminho absoluto de um arquivo de uma geração concluída. Não sai da pasta de áudio."""
        with self.store.lock:
            geracao = self._geracao(geracao_id)
            if geracao.status != GeracaoStatus.OK:
                raise ErroDominio(409, "A geração não concluiu com sucesso")
            if not 0 <= indice < len(geracao.arquivos):
                raise ErroDominio(404, "Arquivo não encontrado nesta geração")
            base = self.pasta_audio.resolve()
            alvo = (base / geracao.arquivos[indice]).resolve()
            if base not in alvo.parents or not alvo.is_file():
                raise ErroDominio(404, "Arquivo não encontrado nesta geração")
            return alvo

    def _contexto(self, video: Video, geracao: Geracao) -> ContextoGeracao:
        gid = geracao.id

        def progresso(pct: float) -> None:
            self._seguro(lambda: self.registrar_progresso(gid, pct))

        def concluir(erro: str | None, arquivos: list[str]) -> None:
            self._seguro(lambda: self.concluir_geracao(gid, erro=erro, arquivos=arquivos))

        def cancelado() -> bool:
            atual = self.store.geracoes.get(gid)
            return atual is None or atual.status == GeracaoStatus.CANCELADA

        pasta = self.pasta_audio / video.serie / f"p{video.parte}" / geracao.etapa / gid
        return ContextoGeracao(
            textos=self._textos_da_etapa(video, geracao.etapa),
            narrador_id=video.narrador_id,
            pasta_saida=pasta,
            progresso=progresso,
            concluir=concluir,
            cancelado=cancelado,
            entradas=self._entradas_da_etapa(video.id, geracao.etapa),
            sinal=lambda: self._seguro(lambda: self.registrar_sinal(gid)),
        )

    @staticmethod
    def _textos_da_etapa(video: Video, etapa: str) -> list[str]:
        """Conteúdo que o motor transforma: blocos para narração, prompts (na ordem das cenas) para imagens."""
        if etapa == "imagens":
            return [c.prompt for c in sorted(video.cenas, key=lambda c: c.n) if c.prompt.strip()]
        return list(video.blocos)

    def definir_cenas(self, video_id: str, cenas: list[Cena]) -> dict[str, Any]:
        with self.store.lock:
            video = self._video(video_id)
            numeros = [c.n for c in cenas]
            if len(set(numeros)) != len(numeros):
                raise ErroDominio(400, "Números de cena repetidos")
            video.cenas = sorted(cenas, key=lambda c: c.n)
            self.store.salvar()
            self._publicar_video(video_id)
            return self._visao(video, self.agora())

    def _entradas_da_etapa(self, video_id: str, etapa: str) -> list[str]:
        """Arquivos que a etapa consome: a última geração OK da etapa de origem, em caminho absoluto."""
        origem = ENTRADA_DA_ETAPA.get(etapa)
        if origem is None:
            return []
        for geracao in self._geracoes_da_etapa(video_id, origem):
            if geracao.status == GeracaoStatus.OK:
                return [str(self.pasta_audio / rel) for rel in geracao.arquivos]
        return []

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
