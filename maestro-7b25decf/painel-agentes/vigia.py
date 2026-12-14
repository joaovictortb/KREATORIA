"""Vigia do painel: sobe o servidor, confere a saúde a cada 10 s e reinicia se cair ou travar.
Aberto pelo atalho em Inicializar do Windows (iniciar.vbs). Só uma cópia roda por vez."""
import ctypes, os, subprocess, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PORTA = int(os.environ.get("PAINEL_PORTA", "8768"))
LOG = AQUI / "dados" / "vigia.log"
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def anotar(msg):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    if LOG.exists() and LOG.stat().st_size > 1_000_000:
        LOG.replace(LOG.with_suffix(".log.1"))
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def saudavel():
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORTA}/saude", timeout=5) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, f"Local\\painel-agentes-vigia-{PORTA}")
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        return
    espera, proc = 2, None
    while True:
        anotar(f"subindo o servidor na porta {PORTA}")
        proc = subprocess.Popen([sys.executable, "-I", "-B", str(AQUI / "servidor" / "servidor.py")],
                                cwd=str(AQUI), creationflags=SEM_JANELA,
                                stdout=subprocess.DEVNULL, stderr=open(AQUI / "dados" / "servidor-stderr.log", "a"))
        inicio, falhas, checado = time.time(), 0, time.time()
        while proc.poll() is None:
            time.sleep(1)
            if time.time() - inicio < 15 or time.time() - checado < 10:
                continue
            checado = time.time()
            falhas = 0 if saudavel() else falhas + 1
            if falhas >= 3:
                anotar("servidor sem resposta há 30 s: reiniciando")
                proc.kill()
                break
        codigo = proc.wait()
        anotar(f"servidor saiu (código {codigo})")
        espera = 2 if time.time() - inicio > 120 else min(espera * 2, 60)
        time.sleep(espera)


if __name__ == "__main__":
    main()
