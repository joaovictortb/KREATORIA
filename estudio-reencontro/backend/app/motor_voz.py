"""Motor de narração: envia cada bloco de texto ao Voice Studio (VoxCPM2) e grava um WAV por bloco.

O trabalho roda em uma thread. Progresso, conclusão e cancelamento passam pelo `ContextoGeracao`,
que o serviço monta; o motor nunca toca no estado persistido diretamente.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx

VOICE_STUDIO_URL = "http://127.0.0.1:3900"
ENGINE_ID = "voxcpm2"
TIMEOUT_BLOCO_S = 900.0
ESPERA_RETENTATIVA_S = 30.0


class ErroVoz(RuntimeError):
    """Falha ao gerar um bloco. A mensagem vai direto para a geração e para a tela de erros."""


@dataclass(frozen=True)
class ContextoGeracao:
    textos: list[str]
    narrador_id: str | None
    pasta_saida: Path
    progresso: Callable[[float], None]
    concluir: Callable[[str | None, list[str]], None]
    cancelado: Callable[[], bool]
    entradas: list[str] = field(default_factory=list)  # arquivos de entrada (ex.: WAVs para legendar)


class MotorVoxCPM2:
    nome = "voxcpm2"

    def __init__(
        self,
        url: str = VOICE_STUDIO_URL,
        cliente: httpx.Client | None = None,
        espera_retentativa_s: float = ESPERA_RETENTATIVA_S,
    ) -> None:
        self._http = cliente or httpx.Client(base_url=url, timeout=TIMEOUT_BLOCO_S)
        self._espera_retentativa_s = espera_retentativa_s

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name="narracao-voxcpm2").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        """Executa todos os blocos em sequência. Chamado pela thread; também usado nos testes."""
        arquivos: list[str] = []
        total = len(contexto.textos)
        try:
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            for indice, texto in enumerate(contexto.textos, start=1):
                if contexto.cancelado():
                    return  # o serviço já marcou a geração como cancelada
                contexto.progresso(100.0 * (indice - 1) / total)
                destino = contexto.pasta_saida / f"bloco{indice:02d}.wav"
                self._sintetizar(texto, contexto.narrador_id, destino)
                arquivos.append(str(destino))
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - qualquer falha vira erro da geração, nunca derruba o processo
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)

    def _sintetizar(self, texto: str, narrador_id: str | None, destino: Path) -> None:
        dados: dict[str, str] = {"text": texto, "engine": ENGINE_ID}
        if narrador_id:
            dados["profile_id"] = narrador_id
        try:
            resposta = self._http.post("/generate", data=dados)
            if resposta.status_code == 503:  # motor carregando: uma retentativa após a espera indicada
                time.sleep(self._espera_retentativa_s)
                resposta = self._http.post("/generate", data=dados)
        except httpx.TransportError as exc:
            raise ErroVoz(f"Voice Studio fora do ar (127.0.0.1:3900): {exc.__class__.__name__}") from exc

        if resposta.status_code != 200:
            raise ErroVoz(f"Voice Studio respondeu {resposta.status_code}: {_detalhe(resposta)}")
        if not resposta.content.startswith(b"RIFF"):
            raise ErroVoz("Voice Studio respondeu 200, mas o corpo não é um WAV")
        destino.write_bytes(resposta.content)


def _detalhe(resposta: httpx.Response) -> str:
    try:
        corpo = resposta.json()
        detalhe = corpo.get("detail") if isinstance(corpo, dict) else None
        return str(detalhe or corpo)[:300]
    except ValueError:
        return resposta.text[:300]
