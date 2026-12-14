"""Fila única das gerações: decide o que roda agora, por recurso do computador.

- placa: um trabalho por vez (Flux, LTX e VoxCPM2 não cabem juntos na memória);
- processador: alguns ao mesmo tempo (legendas, montagem, capa), em paralelo com a placa.

A trava em arquivo (`trava_gpu.py`) continua valendo para dividir a placa com o pipeline. Esta fila
resolve a disputa dentro do painel, inclusive pela memória RAM.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .contexto import ContextoGeracao

PLACA = "placa"
PROCESSADOR = "processador"
MOTORES_DA_PLACA = frozenset({"flux", "ltx", "voxcpm2"})
# Trocar de modelo custa minutos: trabalhos do mesmo motor passam à frente, mas só até este número seguido.
MAX_FURADAS = 4


def recurso_do_motor(nome: str) -> str:
    return PLACA if nome in MOTORES_DA_PLACA else PROCESSADOR


@dataclass
class Pedido:
    gid: str
    motor_nome: str
    motor: Any
    contexto: ContextoGeracao
    urgente: bool = False
    em_thread: bool = False  # True: a vaga só abre quando o motor realmente para


@dataclass
class _Recurso:
    capacidade: int
    esperando: list[Pedido] = field(default_factory=list)
    rodando: dict[str, Pedido] = field(default_factory=dict)
    ultimo_motor: str | None = None
    furadas: int = 0


class Fila:
    """Usa a mesma trava dos dados (reentrante): fila e gerações mudam sempre juntas."""

    def __init__(
        self, trava: threading.RLock, processador: int, ao_iniciar: Callable[[str], None] = lambda _gid: None
    ) -> None:
        self._trava = trava
        self._ao_iniciar = ao_iniciar
        self._recursos = {PLACA: _Recurso(1), PROCESSADOR: _Recurso(max(1, processador))}

    def entrar(self, pedido: Pedido) -> None:
        with self._trava:
            recurso = recurso_do_motor(pedido.motor_nome)
            self._recursos[recurso].esperando.append(pedido)
            self._despachar(recurso)

    def sair(self, gid: str) -> None:
        """A geração terminou ou foi cancelada. Motor em thread ainda pode estar parando: a vaga espera por ele."""
        with self._trava:
            for nome, recurso in self._recursos.items():
                recurso.esperando = [p for p in recurso.esperando if p.gid != gid]
                pedido = recurso.rodando.get(gid)
                if pedido and not pedido.em_thread:
                    del recurso.rodando[gid]
                    self._despachar(nome)

    def priorizar(self, gid: str) -> bool:
        """Põe o pedido como o próximo. Não interrompe o que já está rodando."""
        with self._trava:
            for recurso in self._recursos.values():
                for pedido in recurso.esperando:
                    if pedido.gid == gid:
                        pedido.urgente = True
                        recurso.esperando.remove(pedido)
                        recurso.esperando.insert(0, pedido)
                        return True
            return False

    def posicao(self, gid: str) -> tuple[int, str] | None:
        """(lugar na fila, recurso) de quem ainda não começou."""
        with self._trava:
            for nome, recurso in self._recursos.items():
                for i, pedido in enumerate(self._ordem(recurso), 1):
                    if pedido.gid == gid:
                        return i, nome
            return None

    def retrato(self) -> list[dict[str, Any]]:
        with self._trava:
            return [
                {
                    "recurso": nome,
                    "capacidade": r.capacidade,
                    "rodando": list(r.rodando),
                    "esperando": [p.gid for p in self._ordem(r)],
                }
                for nome, r in self._recursos.items()
            ]

    @staticmethod
    def _escolher(esperando: list[Pedido], ultimo: str | None, furadas: int) -> tuple[Pedido, int]:
        primeiro = esperando[0]
        if primeiro.urgente or primeiro.motor_nome == ultimo or furadas >= MAX_FURADAS:
            return primeiro, 0
        afim = next((p for p in esperando if p.motor_nome == ultimo), None)
        return (afim, furadas + 1) if afim else (primeiro, 0)

    def _ordem(self, recurso: _Recurso) -> list[Pedido]:
        """A ordem em que os pedidos vão realmente começar, se nada mudar."""
        resta, ultimo, furadas = list(recurso.esperando), recurso.ultimo_motor, recurso.furadas
        ordem = []
        while resta:
            pedido, furadas = self._escolher(resta, ultimo, furadas)
            resta.remove(pedido)
            ultimo = pedido.motor_nome
            ordem.append(pedido)
        return ordem

    def _despachar(self, nome: str) -> None:
        recurso = self._recursos[nome]
        while recurso.esperando and len(recurso.rodando) < recurso.capacidade:
            pedido, recurso.furadas = self._escolher(recurso.esperando, recurso.ultimo_motor, recurso.furadas)
            recurso.esperando.remove(pedido)
            recurso.ultimo_motor = pedido.motor_nome
            recurso.rodando[pedido.gid] = pedido
            self._ao_iniciar(pedido.gid)
            pedido.em_thread = callable(getattr(pedido.motor, "executar", None))
            if pedido.em_thread:
                threading.Thread(
                    target=self._executar, args=(nome, pedido), daemon=True, name=f"{nome}-{pedido.motor_nome}"
                ).start()
                continue
            try:
                pedido.motor.iniciar(pedido.contexto)
            except Exception as exc:  # noqa: BLE001 - o motor não pôde começar: vira erro da geração
                recurso.rodando.pop(pedido.gid, None)
                pedido.contexto.concluir(str(exc) or type(exc).__name__, [])

    def _executar(self, nome: str, pedido: Pedido) -> None:
        erro = "O motor terminou sem informar o resultado"
        try:
            pedido.motor.executar(pedido.contexto)
        except Exception as exc:  # noqa: BLE001 - nenhuma falha de motor pode prender a vaga
            erro = str(exc) or type(exc).__name__
        finally:
            try:
                pedido.contexto.concluir(erro, [])  # sem efeito quando a geração já foi concluída ou cancelada
            finally:
                with self._trava:
                    self._recursos[nome].rodando.pop(pedido.gid, None)
                    self._despachar(nome)
