"""Modelo canônico do estúdio e regras de status.

Tudo aqui é puro (sem I/O). Status de etapa nunca é digitado à mão:
é sempre derivado a partir do registro da etapa e das gerações.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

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

# O que cada etapa realmente precisa. Narração e imagens saem do mesmo roteiro e andam em paralelo.
DEPENDE_DE: dict[str, tuple[str, ...]] = {
    "ideia": (),
    "roteiro": ("ideia",),
    "cenas": ("roteiro",),
    "personagens": ("cenas",),
    "imagens": ("personagens",),
    "animacao": ("imagens",),
    "narracao": ("roteiro",),
    "legendas": ("narracao",),
    "montagem": ("animacao", "legendas"),
    "capa": ("montagem",),
    "revisao": ("capa",),
    "agendamento": ("revisao",),
    "publicacao": ("agendamento",),
}
ETAPAS_OPCIONAIS = frozenset({"animacao"})

# Etapas que chamam um motor de IA/processamento. As demais são manuais (aprovação direta).
MOTOR_DA_ETAPA: dict[str, str] = {
    "roteiro": "claude",
    "imagens": "flux",
    "animacao": "ltx",
    "narracao": "voxcpm2",
    "legendas": "whisper",
    "montagem": "ffmpeg",
    "capa": "capa",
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
    id: str = ""  # estável: renumerar ou remover cenas não troca a imagem de ninguém
    n: int = Field(ge=1)
    frase: str = ""
    prompt: str = ""  # prompt de imagem (Flux)
    movimento: str = ""  # prompt de animação; vazio = imagem parada
    ref: str = ""  # referência bíblica mostrada no vídeo
    titulo: str = ""  # título na tela quando a cena abre um bloco
    pronta: bool = False


class Material(BaseModel):
    """Uma tomada: arquivo gerado para uma cena, um bloco ou um formato. Nunca é sobrescrita."""

    id: str
    etapa: str
    alvo: str
    caminho: str  # relativo à pasta de arquivos
    criado_em: float
    geracao_id: str | None = None
    origem: str | None = None  # resumo do que foi usado (ver producao.py)
    meta: dict[str, Any] = Field(default_factory=dict)


class Apresentacao(BaseModel):
    """O que aparece no vídeo montado além das cenas, e o ritmo da fala."""

    titulo_serie: str = ""
    total_partes: int | None = None
    referencia: str = ""
    gancho: str = ""
    chamada_final: str = ""
    linha_final: str = ""
    comenta: str = "AMÉM"
    camera: str = "pan"  # "pan" | "profundidade"
    intervalo_blocos: float = 1.0
    velocidade: float | None = None  # None = a da voz
    pausa_frase: float = 0.45
    pausa_virgula: float = 0.15
    musica: str = ""  # vazio = ESTUDIO_MUSICA


class Visual(BaseModel):
    """Aparência do vídeo. Os valores padrão são o formato aprovado do pipeline, sem nenhuma troca."""

    imagem: str = ""  # estilo da pintura, em inglês; vazio = o que já está no prompt de cada cena
    cor_destaque: str = "#F0C46A"
    cor_texto: str = "#FFFAF0"
    fonte: str = "padrao"  # "padrao" (gancho em Cinzel, títulos em Georgia) | "cinzel" | "georgia" | "segoe"
    legenda: float = 1.0  # tamanho da legenda em relação ao padrão
    fusao: float = 0.45  # segundos de passagem entre as cenas
    musica_lufs: float = -30.0


class Estilo(BaseModel):
    """Modelo reaproveitável. Aplicar copia os valores: mudar o modelo depois não mexe em vídeo nenhum sozinho."""

    id: str
    nome: str
    criado_em: float = 0.0
    visual: Visual = Field(default_factory=Visual)
    camera: str = "pan"
    intervalo_blocos: float = 1.0
    narrador_id: str | None = None  # None = cada vídeo mantém a sua voz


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
    apresentacao: Apresentacao = Field(default_factory=Apresentacao)
    visual: Visual = Field(default_factory=Visual)
    estilo_id: str | None = None  # de onde veio o visual
    materiais: list[Material] = Field(default_factory=list)
    escolhas: dict[str, str] = Field(default_factory=dict)  # "etapa:alvo" -> id do material


class Geracao(BaseModel):
    """Toda chamada a um motor vira uma Geracao."""

    id: str
    video_id: str
    etapa: str
    motor: str
    status: GeracaoStatus
    criada_em: float
    heartbeat: float
    iniciada_em: float | None = None  # None: ainda espera a vez na fila do painel
    progresso_pct: float = 0.0
    erro: str | None = None
    fim: float | None = None
    arquivos: list[str] = Field(default_factory=list)  # caminhos relativos à pasta de áudio
    alvos: list[str] = Field(default_factory=list)  # um por trabalho pedido, na ordem


@dataclass(frozen=True)
class Situacao:
    status: EtapaStatus
    motivo: str = ""
    acao: str | None = None


def id_video(serie: str, parte: int) -> str:
    return f"{serie}/p{parte}"


def concluida(video: Video, etapa: str) -> bool:
    registro = video.etapas.get(etapa)
    return registro is not None and (registro.pulada or registro.aprovada_em is not None)


def dependencias_em_aberto(video: Video, etapa: str) -> list[str]:
    return [e for e in DEPENDE_DE[etapa] if not concluida(video, e)]


def dependentes(etapa: str) -> list[str]:
    """Todas as etapas que usam o resultado desta, direta ou indiretamente, na ordem."""
    achadas = {etapa}
    for e in ETAPAS:  # a ordem de ETAPAS garante que as dependências vêm antes
        if achadas.intersection(DEPENDE_DE[e]):
            achadas.add(e)
    return [e for e in ETAPAS if e in achadas and e != etapa]


def derivar_situacao(
    *,
    registro: EtapaRegistro,
    anterior_ok: bool,
    geracoes: list[Geracao],
    cenas: list[Cena],
    agora: float,
    total: int = 0,
    faltam: int = 0,
) -> Situacao:
    """Deriva o status de uma etapa. `geracoes` são as da etapa, a mais recente primeiro.

    `total` e `faltam` contam os alvos da etapa (cenas, blocos...). Com material para todos, a etapa
    aguarda aprovação mesmo que a última tentativa de refazer um deles tenha falhado.
    """
    if registro.pulada:
        return Situacao(EtapaStatus.PULADA)
    if registro.aprovada_em is not None:
        return Situacao(EtapaStatus.APROVADA)
    if not anterior_ok:
        return Situacao(EtapaStatus.BLOQUEADA, "Aguarda a aprovação da etapa anterior")

    # Pode haver várias ativas (refazer uma cena enquanto outras saem): vale a que está rodando.
    ativas = [g for g in geracoes if g.status in ATIVAS]
    rodando = [g for g in ativas if g.status == GeracaoStatus.RODANDO]
    ultima = next(iter(rodando or ativas or geracoes), None)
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

    falhou = ultima is not None and ultima.status == GeracaoStatus.ERRO
    erro = (ultima.erro if ultima else None) or "Falha sem mensagem"
    if total and not faltam:
        aviso = f"A última tentativa falhou: {erro.rstrip('.')}. O material anterior continua valendo"
        return Situacao(EtapaStatus.AGUARDANDO, aviso if falhou else "Material gerado. Aguarda sua aprovação")
    if falhou:
        prontos = f" ({total - faltam} de {total} já prontos)" if 0 < faltam < total else ""
        return Situacao(EtapaStatus.ERRO, erro + prontos, "Reprocessar")
    if total:
        return Situacao(EtapaStatus.PRONTA, f"Faltam {faltam} de {total}" if faltam < total else "")

    if ultima is not None and ultima.status == GeracaoStatus.OK:
        return Situacao(EtapaStatus.AGUARDANDO, "Material gerado. Aguarda sua aprovação")

    if cenas and all(cena.pronta for cena in cenas):
        return Situacao(EtapaStatus.AGUARDANDO, "Aguarda sua aprovação")

    return Situacao(EtapaStatus.PRONTA)
