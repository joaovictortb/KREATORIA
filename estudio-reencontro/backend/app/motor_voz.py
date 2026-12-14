"""Motor de narração: envia cada bloco de texto ao Voice Studio (VoxCPM2) e grava um WAV por bloco.

O trabalho roda em uma thread. Progresso, conclusão e cancelamento passam pelo `ContextoGeracao`,
que o serviço monta; o motor nunca toca no estado persistido diretamente.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from pathlib import Path

import httpx

from .config import VOICE_STUDIO_URL
from .contexto import ContextoGeracao, pulsando
from .pipeline import revisar_voz
from .trava_gpu import TravaGpu

ENGINE_ID = "voxcpm2"
TIMEOUT_BLOCO_S = 900.0
ESPERA_RETENTATIVA_S = 30.0


class ErroVoz(RuntimeError):
    """Falha ao gerar um bloco. A mensagem vai direto para a geração e para a tela de erros."""


class MotorVoxCPM2:
    nome = "voxcpm2"

    def __init__(
        self,
        url: str = VOICE_STUDIO_URL,
        cliente: httpx.Client | None = None,
        espera_retentativa_s: float = ESPERA_RETENTATIVA_S,
        trava: TravaGpu | None = None,
        liberar_memoria: Callable[[], None] = lambda: None,
    ) -> None:
        """`liberar_memoria` descarrega outros modelos do painel. Roda antes de pegar a trava: quem está
        sendo descarregado pode estar esperando por ela."""
        self._http = cliente or httpx.Client(base_url=url, timeout=TIMEOUT_BLOCO_S)
        self._espera_retentativa_s = espera_retentativa_s
        self._trava = trava
        self._liberar_memoria = liberar_memoria

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name="narracao-voxcpm2").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        """Executa todos os blocos em sequência. Chamado pela thread; também usado nos testes."""
        arquivos: list[str] = []
        trabalhos = contexto.lista()
        total = len(trabalhos)
        try:
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            with pulsando(contexto):
                self._liberar_memoria()
                with self._placa(contexto) as com_placa:
                    if not com_placa:
                        return  # cancelada enquanto esperava a placa
                    for indice, trabalho in enumerate(trabalhos):
                        if contexto.cancelado():
                            return  # o serviço já marcou a geração como cancelada
                        contexto.progresso(100.0 * indice / total)
                        destino = contexto.destino(trabalho, "bloco", ".wav")
                        self._sintetizar(trabalho.texto, contexto.narrador_id, destino, trabalho.semente)
                        arquivos.append(str(destino))
                        contexto.entregar(trabalho, str(destino), {"revisao": revisar_voz(destino, trabalho.texto)})
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - qualquer falha vira erro da geração, nunca derruba o processo
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)

    def _placa(self, contexto: ContextoGeracao) -> AbstractContextManager[bool]:
        if self._trava is None:
            return nullcontext(True)
        return self._trava.segurar("narração (painel)", contexto.cancelado)

    def _sintetizar(self, texto: str, narrador_id: str | None, destino: Path, semente: int = 0) -> None:
        dados: dict[str, str] = {"text": texto, "engine": ENGINE_ID}
        if narrador_id:
            dados["profile_id"] = narrador_id
        if semente:  # refazer um bloco com a mesma semente devolveria o mesmo áudio
            dados["seed"] = str(semente)
        try:
            resposta = self._http.post("/generate", data=dados)
            if resposta.status_code == 503:  # motor carregando: uma retentativa após a espera indicada
                time.sleep(self._espera_retentativa_s)
                resposta = self._http.post("/generate", data=dados)
        except httpx.TransportError as exc:
            raise ErroVoz(f"Voice Studio fora do ar ({self._http.base_url}): {exc.__class__.__name__}") from exc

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
