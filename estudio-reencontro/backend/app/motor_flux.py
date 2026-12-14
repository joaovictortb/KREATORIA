"""Motor de imagens: Flux.1 schnell via o processo residente `estudio.flux_residente`.

O residente mantém o modelo carregado entre pedidos. Protocolo (uma linha JSON por pedido):
    entrada: {"prompt", "saida", "seed", "formato", "progresso"}
    saída:   {"ok": true, "saida", "segundos"}  ou  {"ok": false, "erro"}
Só um pedido por vez: o processo é serial e a placa não comporta dois. A trava da placa é pega
pelo próprio residente, a cada imagem.
"""

from __future__ import annotations

import contextlib
import json
import os
import queue
import subprocess
import threading
from pathlib import Path
from typing import Any, Protocol

from .config import PASTA_PIPELINE, PYTHON_PIPELINE
from .contexto import ContextoGeracao, pulsando
from .trava_gpu import TravaGpu

DONO_FLUX = "flux residente"  # como o residente se identifica na trava da placa
TIMEOUT_PEDIDO_S = 900.0


class ErroFlux(RuntimeError):
    """Falha de um pedido ao Flux. A mensagem vai para a geração."""


class Residente(Protocol):
    def pedir(self, pedido: dict[str, Any]) -> dict[str, Any]: ...


class ProcessoResidente:
    """Mantém um `python -m estudio.flux_residente` vivo e envia pedidos por stdin/stdout."""

    def __init__(
        self,
        comando: list[str] | None = None,
        cwd: Path = PASTA_PIPELINE,
        timeout_s: float = TIMEOUT_PEDIDO_S,
        trava: TravaGpu | None = None,
    ) -> None:
        self._comando = comando or [PYTHON_PIPELINE, "-m", "estudio.flux_residente"]
        self._cwd = cwd
        self._timeout_s = timeout_s
        self._trava_gpu = trava
        self._proc: subprocess.Popen[str] | None = None
        self._linhas: queue.Queue[str | None] = queue.Queue()
        self._trava = threading.Lock()

    def _garantir_processo(self) -> subprocess.Popen[str]:
        if self._proc is None or self._proc.poll() is not None:
            if not self._cwd.is_dir():
                raise ErroFlux(f"pasta do pipeline não encontrada: {self._cwd} (defina ESTUDIO_PIPELINE)")
            self._proc = subprocess.Popen(
                self._comando,
                cwd=str(self._cwd),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                encoding="utf-8",
                bufsize=1,
                # Windows: sem isso o filho lê stdin em cp1252 e corrompe acentos nos caminhos/prompts.
                env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            )
            self._linhas = queue.Queue()
            threading.Thread(target=self._ler, args=(self._proc, self._linhas), daemon=True, name="flux-saida").start()
        return self._proc

    @staticmethod
    def _ler(proc: subprocess.Popen[str], linhas: queue.Queue[str | None]) -> None:
        """Leitura em thread própria: `readline` não aceita tempo limite."""
        assert proc.stdout is not None
        with contextlib.suppress(OSError, ValueError):
            for linha in proc.stdout:
                linhas.put(linha)
        linhas.put(None)  # fim da saída: o processo encerrou

    def pedir(self, pedido: dict[str, Any]) -> dict[str, Any]:
        with self._trava:
            proc = self._garantir_processo()
            try:
                assert proc.stdin is not None
                proc.stdin.write(json.dumps(pedido, ensure_ascii=False) + "\n")
                proc.stdin.flush()
            except OSError as exc:
                self._matar()
                raise ErroFlux(f"processo residente indisponível: {exc}") from exc
            return self._esperar_resposta()

    def _esperar_resposta(self) -> dict[str, Any]:
        """O tempo em que outro trabalho está com a placa não conta para o limite."""
        passo = min(1.0, self._timeout_s)
        gasto = 0.0
        while gasto < self._timeout_s:
            try:
                linha = self._linhas.get(timeout=passo)
            except queue.Empty:
                if not self._placa_com_outro():
                    gasto += passo
                continue
            if linha is None:  # o processo morreu no meio do pedido
                self._matar()
                raise ErroFlux("processo residente encerrou durante o pedido")
            try:
                resposta = json.loads(linha)
            except ValueError:
                continue  # aviso de alguma biblioteca na saída padrão, não é a resposta
            if isinstance(resposta, dict) and "ok" in resposta:
                return resposta
        self._matar()  # sem matar, a resposta atrasada seria lida como a do pedido seguinte
        raise ErroFlux(f"Flux não respondeu em {self._timeout_s:.0f} s; o processo foi encerrado")

    def _placa_com_outro(self) -> bool:
        dono = self._trava_gpu.dono() if self._trava_gpu else None
        return dono is not None and not dono.startswith(DONO_FLUX)

    def _matar(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            self._proc.kill()
            self._proc.wait(timeout=30)
        self._proc = None

    def encerrar(self) -> None:
        """Fecha o stdin: o residente descarrega os modelos e sai. Se não sair, é encerrado à força."""
        with self._trava:
            if self._proc is not None and self._proc.poll() is None:
                with contextlib.suppress(OSError, subprocess.TimeoutExpired):
                    if self._proc.stdin:
                        self._proc.stdin.close()
                    self._proc.wait(timeout=120)
            self._matar()


class MotorFlux:
    nome = "flux"

    def __init__(self, residente: Residente | None = None) -> None:
        self._residente: Residente = residente or ProcessoResidente()

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name="imagens-flux").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        arquivos: list[str] = []
        trabalhos = contexto.lista()
        total = len(trabalhos)
        try:
            if total == 0:
                raise ValueError("Nenhuma cena com prompt de imagem")
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            with pulsando(contexto):
                for indice, trabalho in enumerate(trabalhos):
                    if contexto.cancelado():
                        return
                    contexto.progresso(100.0 * indice / total)
                    destino = contexto.destino(trabalho, "cena", ".png")
                    semente = trabalho.semente or 7000 + trabalho.n
                    resposta = self._residente.pedir(
                        {
                            "prompt": trabalho.texto,
                            "saida": str(destino),
                            "seed": semente,
                            "formato": contexto.formato,
                        }
                    )
                    if not resposta.get("ok"):
                        raise ErroFlux(resposta.get("erro") or "Flux recusou o pedido sem mensagem")
                    arquivos.append(str(destino))
                    contexto.entregar(trabalho, str(destino), {"semente": semente})
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - falha vira erro da geração, nunca derruba o processo
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)
