"""Leituras reais do hardware e dos serviços locais. Nada aqui é estimado."""

from __future__ import annotations

import socket
import subprocess
from dataclasses import asdict, dataclass
from urllib.parse import urlsplit

from .config import VOICE_STUDIO_URL

_VOZ = urlsplit(VOICE_STUDIO_URL)
VOICE_STUDIO_HOST = _VOZ.hostname or "127.0.0.1"
VOICE_STUDIO_PORTA = _VOZ.port or 80


def voice_studio_ativo(
    host: str = VOICE_STUDIO_HOST, porta: int = VOICE_STUDIO_PORTA, timeout: float = 0.5
) -> bool:
    try:
        with socket.create_connection((host, porta), timeout=timeout):
            return True
    except OSError:
        return False


@dataclass(frozen=True)
class GpuLeitura:
    nome: str
    memoria_total_mib: int
    memoria_usada_mib: int
    uso_pct: int
    temperatura_c: int

    def para_dict(self) -> dict:
        return asdict(self)


def ler_gpu() -> GpuLeitura | None:
    """Consulta o nvidia-smi. Devolve None se indisponível (sem GPU, sem driver ou timeout)."""
    try:
        saida = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.used,utilization.gpu,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=3,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    primeira = saida.splitlines()[0] if saida else ""
    partes = [p.strip() for p in primeira.split(",")]
    if len(partes) != 5:
        return None
    try:
        return GpuLeitura(
            nome=partes[0],
            memoria_total_mib=int(partes[1]),
            memoria_usada_mib=int(partes[2]),
            uso_pct=int(float(partes[3])),
            temperatura_c=int(float(partes[4])),
        )
    except ValueError:
        return None
