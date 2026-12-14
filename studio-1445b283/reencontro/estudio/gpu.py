"""Trava exclusiva da placa de vídeo, entre processos.

Uso:
    with trava_gpu("imagens moises p0"):
        ...  # só um processo do estúdio usa a GPU por vez

Ao pegar a trava: pede ao Voice Studio para descarregar os modelos de voz e espera a memória da placa
e a RAM ficarem livres o bastante. Quem segura a trava fica registrado em D:/caches/gpu.lock.json (o painel lê).
"""
import contextlib, json, msvcrt, os, subprocess, time

import requests

TRAVA = r"D:\caches\gpu.lock"
INFO = r"D:\caches\gpu.lock.json"
VOICE_STUDIO = "http://127.0.0.1:3900"
VRAM_LIVRE_MIN_MB = 6000   # SDXL fp16 com offload e LTX 2B fp8 cabem com ~6 GB livres
RAM_LIVRE_MIN_GB = 6.0


def vram_livre_mb():
    """VRAM livre; 0 se o driver não responde (reset da placa / TDR, 12/12): quem espera memória segue esperando."""
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=30)
        return int(r.stdout.strip().splitlines()[0])
    except (ValueError, IndexError, subprocess.TimeoutExpired):
        return 0


def ram_livre_gb():
    import ctypes

    class MEM(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MEM(); m.dwLength = ctypes.sizeof(MEM)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 1024 ** 3


def descarregar_voice_studio():
    """Tira os modelos de voz da placa. Voice Studio desligado não é erro."""
    try:
        r = requests.get(f"{VOICE_STUDIO}/model/loaded", timeout=5).json()
        for m in r.get("models", []):
            # não confiar em vram_mb: VoxCPM2 informa 0 MB e ocupa a placa inteira (10/12)
            if m.get("unloadable", True) and (m.get("device") == "cuda" or m.get("vram_mb", 0) > 0):
                requests.post(f"{VOICE_STUDIO}/model/unload/{m['id']}", timeout=60)
    except requests.RequestException:
        pass


def esperar_memoria(precisa_vram_mb, precisa_ram_gb, limite_s=600):
    t0 = time.time()
    while True:
        vram, ram = vram_livre_mb(), ram_livre_gb()
        if vram >= precisa_vram_mb and ram >= precisa_ram_gb:
            return vram, ram
        if time.time() - t0 > limite_s:
            raise RuntimeError(f"memória insuficiente após {limite_s} s: placa {vram} MB livres "
                               f"(precisa {precisa_vram_mb}), RAM {ram:.1f} GB (precisa {precisa_ram_gb})")
        time.sleep(10)


@contextlib.contextmanager
def trava_gpu(dono, vram_mb=VRAM_LIVRE_MIN_MB, ram_gb=RAM_LIVRE_MIN_GB, liberar_voz=True):
    os.makedirs(os.path.dirname(TRAVA), exist_ok=True)
    fh = open(TRAVA, "a+")
    avisou = False
    while True:  # espera a vez (outro processo do estúdio pode estar usando a placa)
        try:
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            break
        except OSError:
            if not avisou:
                print(f"[gpu] esperando a placa ficar livre ({dono})", flush=True); avisou = True
            time.sleep(5)
    try:
        if liberar_voz:
            descarregar_voice_studio()
        vram, ram = esperar_memoria(vram_mb, ram_gb)
        json.dump({"dono": dono, "pid": os.getpid(), "desde": time.time()}, open(INFO, "w", encoding="utf-8"))
        print(f"[gpu] trava com {dono}: placa {vram} MB livres, RAM {ram:.1f} GB livres", flush=True)
        yield
    finally:
        with contextlib.suppress(OSError):
            os.remove(INFO)
        fh.seek(0)
        msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        fh.close()
