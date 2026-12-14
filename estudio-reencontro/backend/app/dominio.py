"""Modelo canônico do estúdio e regras de status.

Tudo aqui é puro (sem I/O). Status de etapa nunca é digitado à mão:
é sempre derivado a partir do registro da etapa e das gerações.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, Field

ETAPAS: tuple[str, ...] = (
    "ideia",
    "roteiro",
    "cenas",
    "personagens",
    "imagens",
    "animacao",
    "narracao",
    "legendas",
    "montagem",
    "capa",
    "revisao",
    "agendamento",
    "publicacao",
)
ETAPAS_OPCIONAIS = frozenset({"animacao"})

# Etapas que chamam um motor de IA/processamento. As demais são manuais (aprovação direta).
MOTOR_DA_ETAPA: dict[str, str] = {
    "roteiro": "claude",
    "imagens": "flux",
    "narracao": "voxcpm2",
    "legendas": "whisper",
    "montagem": "ffmpeg",
}

# Etapas com motor que o João também pode fazer à mão enquanto o motor não estiver conectado.
ETAPAS_COM_VERSAO_MANUAL = frozenset({"roteiro"})

HEARTBEAT_VIVO_S = 30.0
HEARTBEAT_MORTO_S = 300.0
SLA_FILA_S = 1800.0


class EtapaStatus(StrEnum):
    BLOQUEADA = "bloqueada"
    PRONTA = "pronta_para_iniciar"
    NA_FILA = "na_fila"
    GERANDO = "gerando"
    AGUARDANDO = "aguardando_aprovacao"
    APROVADA = "aprovada"
    PULADA = "pulada"
    ERRO = "erro"
    TRAVADA = "travada"


class GeracaoStatus(StrEnum):
    NA_FILA = "na_fila"
    RODANDO = "rodando"
    OK = "ok"
    ERRO = "erro"
    CANCELADA = "cancelada"


ATIVAS = frozenset({GeracaoStatus.NA_FILA, GeracaoStatus.RODANDO})


class EtapaRegistro(BaseModel):
    """Fatos registrados pelo João (aprovação/pulo). Não guarda status derivado."""

    aprovada_em: float | None = None
    pulada: bool = False


class Cena(BaseModel):
    n: int = Field(ge=1)
    frase: str = ""
    prompt: str = ""  # prompt de imagem (Flux)
    pronta: bool = False


class Video(BaseModel):
    id: str
    serie: str
    parte: int = Field(ge=1)
    titulo: str
    formatos: list[str] = Field(default_factory=lambda: ["9:16"])
    narrador_id: str | None = None
    arquivado: bool = False
    criado_em: float
    etapas: dict[str, EtapaRegistro] = Field(default_factory=dict)
    cenas: list[Cena] = Field(default_factory=list)
    blocos: list[str] = Field(default_factory=list)  # texto de narração, um item por bloco


class Geracao(BaseModel):
    """Toda chamada a um motor vira uma Geracao."""

    id: str
    video_id: str
    etapa: str
    motor: str
    status: GeracaoStatus
    criada_em: float
    heartbeat: float
    progresso_pct: float = 0.0
    erro: str | None = None
    fim: float | None = None
    arquivos: list[str] = Field(default_factory=list)  # caminhos relativos à pasta de áudio


@dataclass(frozen=True)
class Situacao:
    status: EtapaStatus
    motivo: str = ""
    acao: str | None = None


def id_video(serie: str, parte: int) -> str:
    return f"{serie}/p{parte}"


def anterior_concluida(video: Video, etapa: str) -> bool:
    """A primeira etapa sempre pode começar. As demais exigem a anterior aprovada ou pulada."""
    indice = ETAPAS.index(etapa)
    if indice == 0:
        return True
    anterior = ETAPAS[indice - 1]
    registro = video.etapas.get(anterior)
    if registro is None:
        return False
    return registro.pulada or registro.aprovada_em is not None


def derivar_situacao(
    *,
    registro: EtapaRegistro,
    anterior_ok: bool,
    geracoes: list[Geracao],
    cenas: list[Cena],
    agora: float,
) -> Situacao:
    """Deriva o status de uma etapa. `geracoes` são as da etapa, a mais recente primeiro."""
    if registro.pulada:
        return Situacao(EtapaStatus.PULADA)
    if registro.aprovada_em is not None:
        return Situacao(EtapaStatus.APROVADA)
    if not anterior_ok:
        return Situacao(EtapaStatus.BLOQUEADA, "Aguarda a aprovação da etapa anterior")

    ultima = geracoes[0] if geracoes else None
    if ultima is not None and ultima.status in ATIVAS:
        if ultima.status == GeracaoStatus.NA_FILA:
            espera_min = int((agora - ultima.criada_em) // 60)
            # Esperar a placa por muito tempo é normal; só está travada se o motor também parou de dar sinal.
            if agora - ultima.criada_em > SLA_FILA_S and agora - ultima.heartbeat > HEARTBEAT_MORTO_S:
                return Situacao(
                    EtapaStatus.TRAVADA,
                    f"Na fila há {espera_min} min (acima do limite)",
                    "Cancelar e repetir",
                )
            return Situacao(EtapaStatus.NA_FILA, "Aguardando o motor")
        silencio = agora - ultima.heartbeat
        if silencio > HEARTBEAT_MORTO_S:
            return Situacao(
                EtapaStatus.TRAVADA,
                f"Sem sinal do motor há {int(silencio // 60)} min",
                "Cancelar e repetir",
            )
        return Situacao(EtapaStatus.GERANDO, f"{ultima.progresso_pct:.0f}%")

    if ultima is not None and ultima.status == GeracaoStatus.ERRO:
        return Situacao(EtapaStatus.ERRO, ultima.erro or "Falha sem mensagem", "Reprocessar")

    if ultima is not None and ultima.status == GeracaoStatus.OK:
        return Situacao(EtapaStatus.AGUARDANDO, "Material gerado. Aguarda sua aprovação")

    if cenas and all(cena.pronta for cena in cenas):
        return Situacao(EtapaStatus.AGUARDANDO, "Aguarda sua aprovação")

    return Situacao(EtapaStatus.PRONTA)
