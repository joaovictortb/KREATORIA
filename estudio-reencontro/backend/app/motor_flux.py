"""Motor de imagens: Flux.1 schnell via o processo residente `estudio.flux_residente`.

O residente mantém o modelo carregado entre pedidos. Protocolo (uma linha JSON por pedido):
    entrada: {"prompt", "saida", "seed", "formato", "progresso"}
    saída:   {"ok": true, "saida", "segundos"}  ou  {"ok": false, "erro"}
Só um pedido por vez: o processo é serial e a placa não comporta dois.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, Protocol

from .motor_voz import ContextoGeracao

# Pasta do projeto que contém o pacote `estudio` (onde o residente é executado).
PASTA_RESIDENTE = Path("D:/agentes/os-xilas/studio-1445b283/reencontro")
FORMATO_9_16 = "v"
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
        cwd: Path = PASTA_RESIDENTE,
        timeout_s: float = TIMEOUT_PEDIDO_S,
    ) -> None:
        self._comando = comando or [sys.executable, "-m", "estudio.flux_residente"]
        self._cwd = cwd
        self._timeout_s = timeout_s
        self._proc: subprocess.Popen[str] | None = None
        self._trava = threading.Lock()

    def _garantir_processo(self) -> subprocess.Popen[str]:
        if self._proc is None or self._proc.poll() is not None:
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
        return self._proc

    def pedir(self, pedido: dict[str, Any]) -> dict[str, Any]:
        with self._trava:
            proc = self._garantir_processo()
            try:
                assert proc.stdin is not None and proc.stdout is not None
                proc.stdin.write(json.dumps(pedido, ensure_ascii=False) + "\n")
                proc.stdin.flush()
                linha = proc.stdout.readline()
            except OSError as exc:
                self._proc = None
                raise ErroFlux(f"processo residente indisponível: {exc}") from exc
            if not linha:  # o processo morreu no meio do pedido
                self._proc = None
                raise ErroFlux("processo residente encerrou durante o pedido")
            return json.loads(linha)

    def encerrar(self) -> None:
        """Fecha o stdin: o residente descarrega os modelos e sai."""
        with self._trava:
            if self._proc is not None and self._proc.poll() is None:
                if self._proc.stdin:
                    self._proc.stdin.close()
                self._proc.wait(timeout=120)
            self._proc = None


class MotorFlux:
    nome = "flux"

    def __init__(self, residente: Residente | None = None) -> None:
        self._residente: Residente = residente or ProcessoResidente()

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name="imagens-flux").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        """`contexto.textos` são os prompts, um por cena, na ordem das cenas."""
        arquivos: list[str] = []
        total = len(contexto.textos)
        try:
            if total == 0:
                raise ValueError("Nenhuma cena com prompt de imagem")
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            for indice, prompt in enumerate(contexto.textos, start=1):
                if contexto.cancelado():
                    return
                contexto.progresso(100.0 * (indice - 1) / total)
                destino = contexto.pasta_saida / f"cena{indice:02d}.png"
                resposta = self._residente.pedir(
                    {
                        "prompt": prompt,
                        "saida": str(destino),
                        "seed": 7000 + indice,
                        "formato": FORMATO_9_16,
                    }
                )
                if not resposta.get("ok"):
                    raise ErroFlux(resposta.get("erro") or "Flux recusou o pedido sem mensagem")
                arquivos.append(str(destino))
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - falha vira erro da geração, nunca derruba o processo
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)
