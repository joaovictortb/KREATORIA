"""Narração com as vozes do pipeline: mesma receita aprovada (conferência no Whisper, timbre, tom e respiros).

Voz escolhida na lista (arquivo .json de vozes/) passa por aqui. Sem voz escolhida, ou com um perfil do
Voice Studio, continua valendo o `MotorVoxCPM2`.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from pathlib import Path

from .config import PYTHON_PIPELINE
from .contexto import ContextoGeracao, pulsando
from .montagem import arquivo_palavras
from .motor_voz import MotorVoxCPM2
from .pipeline import PONTES, revisar_voz
from .processo import rodar
from .trava_gpu import TravaGpu

DONO = "narração (painel)"


class MotorNarracao:
    nome = "voxcpm2"

    def __init__(
        self,
        studio: MotorVoxCPM2,
        trava: TravaGpu | None = None,
        liberar_memoria: Callable[[], None] = lambda: None,
        comando: list[str] | None = None,
    ) -> None:
        self._studio = studio
        self._trava = trava
        self._liberar_memoria = liberar_memoria
        self._comando = comando or [PYTHON_PIPELINE, str(PONTES / "narrar.py")]

    def iniciar(self, contexto: ContextoGeracao) -> None:
        threading.Thread(target=self.executar, args=(contexto,), daemon=True, name="narracao-pipeline").start()

    def executar(self, contexto: ContextoGeracao) -> None:
        if not (contexto.narrador_id or "").endswith(".json"):
            self._studio.executar(contexto)
            return
        arquivos: list[str] = []
        trabalhos = contexto.lista()
        destinos: list[Path] = []

        def ao_ler(linha: str) -> None:
            if not linha.startswith("PRONTO "):
                return
            pronto = json.loads(linha.removeprefix("PRONTO "))
            trabalho, destino = trabalhos[pronto["indice"]], destinos[pronto["indice"]]
            arquivo_palavras(destino).write_text(json.dumps(pronto["palavras"], ensure_ascii=False), encoding="utf-8")
            arquivos.append(str(destino))
            meta = {"revisao": revisar_voz(destino, trabalho.texto), "conferencia": pronto["nota"]}
            contexto.entregar(trabalho, str(destino), meta)
            contexto.progresso(100.0 * len(arquivos) / len(trabalhos))

        try:
            assert contexto.video is not None
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            for t in trabalhos:
                destinos.append(contexto.destino(t, "bloco", ".wav"))
            a = contexto.video.apresentacao
            conteudo = {
                "voz": contexto.narrador_id,
                "velocidade": a.velocidade,
                "pausa_frase": a.pausa_frase,
                "pausa_virgula": a.pausa_virgula,
                "itens": [
                    {"indice": i, "texto": t.texto, "semente": t.semente, "saida": str(destinos[i])}
                    for i, t in enumerate(trabalhos)
                ],
            }
            pedido = contexto.pasta_saida / "pedido.json"
            pedido.write_text(json.dumps(conteudo, ensure_ascii=False), encoding="utf-8")
            contexto.progresso(0.0)
            with pulsando(contexto):
                self._liberar_memoria()
                if not rodar([*self._comando, str(pedido)], contexto, ao_ler, esperando_placa=self._esperando):
                    return
            contexto.concluir(None, arquivos)
        except Exception as exc:  # noqa: BLE001 - falha vira erro da geração, nunca derruba o processo
            contexto.concluir(str(exc) or type(exc).__name__, arquivos)

    def _esperando(self) -> bool:
        dono = self._trava.dono() if self._trava else None
        return dono is not None and dono != DONO
