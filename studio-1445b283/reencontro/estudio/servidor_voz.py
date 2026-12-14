"""Liga o Voice Studio só durante a narração e desliga no fim.

Motivo (10/12): descarregar o modelo devolve a placa, mas o processo segura ~13 GB de RAM,
e o carregamento do SDXL seguinte cai com 0xC0000005. Processo desligado = memória devolvida.

Se o servidor já estava no ar (aberto pelo João, por exemplo), usa e NÃO derruba.
"""
import contextlib, os, subprocess, time

import requests

API = "http://127.0.0.1:3900"
RAIZ = r"D:\voicestudio"
PYTHON = os.path.join(RAIZ, "src", ".venv", "Scripts", "python.exe")
LOG = os.path.join(RAIZ, "backend_estudio.log")
AMBIENTE = {
    "HF_HOME": r"D:\caches\hf", "HF_HUB_CACHE": r"D:\caches\hf\hub", "HUGGINGFACE_HUB_CACHE": r"D:\caches\hf\hub",
    "TRANSFORMERS_CACHE": r"D:\caches\hf\transformers", "TORCH_HOME": r"D:\caches\torch",
    "PIP_CACHE_DIR": r"D:\caches\pip", "UV_CACHE_DIR": r"D:\caches\uv",
    "OMNIVOICE_DATA_DIR": os.path.join(RAIZ, "data"), "OMNIVOICE_PORT": "3900", "PYTHONIOENCODING": "utf-8",
}


def no_ar():
    try:
        return requests.get(f"{API}/model/loaded", timeout=5).status_code == 200
    except requests.RequestException:
        return False


_nosso = None   # processo do Voice Studio aberto por esta narração (derrubado no fim)


def _pids_na_porta():
    r = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True, encoding="oem", errors="replace")
    return {int(l.split()[-1]) for l in r.stdout.splitlines()
            if "127.0.0.1:3900 " in l and "LISTENING" in l and l.split()[-1].isdigit()}


def _subir(espera_s):
    global _nosso
    with open(LOG, "a", encoding="utf-8") as log:
        _nosso = subprocess.Popen([PYTHON, "-m", "uvicorn", "main:app", "--app-dir", "backend", "--host", "127.0.0.1", "--port", "3900"],
                                  cwd=os.path.join(RAIZ, "src"), env={**os.environ, **AMBIENTE}, stdout=log, stderr=subprocess.STDOUT,
                                  creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    t0 = time.time()
    while not no_ar():
        if _nosso.poll() is not None:
            raise RuntimeError(f"Voice Studio não subiu (código {_nosso.returncode}); veja {LOG}")
        if time.time() - t0 > espera_s:
            raise RuntimeError(f"Voice Studio não respondeu em {espera_s} s; veja {LOG}")
        time.sleep(3)
    print(f"[voz] Voice Studio ligado (pid {_nosso.pid})", flush=True)


def _derrubar():
    global _nosso
    pids = _pids_na_porta() | ({_nosso.pid} if _nosso else set())
    for pid in pids:   # /T derruba também o python filho (uv) que segura o modelo
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    _nosso = None
    t0 = time.time()
    while _pids_na_porta() and time.time() - t0 < 30:
        time.sleep(1)


def reiniciar(espera_s=240):
    """Geração travada (503 "abandoned", timeout, conexão caída): o job preso segura a placa e não dá para
    matar pela API; a saída é derrubar o servidor e subir limpo. Só chamar com a trava da GPU na mão."""
    print("[voz] Voice Studio travado: reiniciando", flush=True)
    _derrubar()
    _subir(espera_s)


@contextlib.contextmanager
def voz_ligada(espera_s=240):
    if no_ar():
        try:
            yield
        finally:
            if _nosso:   # já estava no ar, mas foi reiniciado por nós durante a narração
                _derrubar(); print("[voz] Voice Studio desligado: placa e RAM devolvidas", flush=True)
        return
    try:
        _subir(espera_s)
        yield
    finally:
        _derrubar()
        print("[voz] Voice Studio desligado: placa e RAM devolvidas", flush=True)
