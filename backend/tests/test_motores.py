import subprocess

from app import motores


def test_ler_gpu_aceita_temperatura_decimal_do_nvidia_smi(monkeypatch):
    saida = "NVIDIA GeForce RTX 5060 Ti, 8151, 7637, 53, 46.30\n"

    def falso_run(*_a, **_k):
        return subprocess.CompletedProcess(args=[], returncode=0, stdout=saida, stderr="")

    monkeypatch.setattr(motores.subprocess, "run", falso_run)
    gpu = motores.ler_gpu()
    assert gpu is not None
    assert gpu.nome == "NVIDIA GeForce RTX 5060 Ti"
    assert gpu.memoria_usada_mib == 7637
    assert gpu.uso_pct == 53
    assert gpu.temperatura_c == 46


def test_ler_gpu_sem_nvidia_smi_devolve_none(monkeypatch):
    def sem_binario(*_a, **_k):
        raise FileNotFoundError("nvidia-smi")

    monkeypatch.setattr(motores.subprocess, "run", sem_binario)
    assert motores.ler_gpu() is None
