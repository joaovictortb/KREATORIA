"""Estúdio ao vivo. Só escuta em 127.0.0.1, só lê as pastas do projeto, não usa IA nem token."""
import json, re, subprocess, sys, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, quote

BIN = Path(__file__).resolve().parent
SHARED = BIN.parent
PROJ = SHARED / "video" / "jose-v3"
OUT = SHARED / "frameforge-projects" / "jose-egito" / "out"
PORT = 8767
URL = f"http://127.0.0.1:{PORT}/"
TYPES = {".png": "image/png", ".mp4": "video/mp4", ".mp3": "audio/mpeg"}


def mtime(p):
    try: return p.stat().st_mtime
    except OSError: return 0


def read_json(p, default):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError): return default


def link(p):
    return "/f?p=" + quote(p.relative_to(SHARED).as_posix()) + f"&t={int(mtime(p))}"


def gpu():
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu",
                            "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5)
        u, used, total, temp = [int(x) for x in r.stdout.splitlines()[0].split(",")]
        return {"uso": u, "mem": used, "total": total, "temp": temp}
    except Exception:
        return None


def download():
    """Progresso do download do modelo de animação, lido do registro."""
    log = PROJ / "dl.py.log"
    try: lines = log.read_text(encoding="utf-8", errors="ignore").split("\n")
    except OSError: return None
    lines = [x.strip() for x in lines if x.strip()]
    if not lines: return None
    if lines[-1] == "DONE": return {"nome": "modelo de vídeo", "pct": 100, "ativo": False}
    m = re.match(r"(.+) (\d+) %$", lines[-1])
    if not m: return None
    return {"nome": m[1].split("/")[-1], "pct": int(m[2]), "ativo": time.time() - mtime(log) < 90}


_procs = [0, []]


def programas():
    """Programas de criação rodando agora (só o nome do programa e do script)."""
    if time.time() - _procs[0] > 8:
        _procs[0] = time.time()
        cmd = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%' or Name like 'ffmpeg%' or Name like 'sd%.exe'\""
               " | ForEach-Object { $_.Name + '|' + $_.CommandLine }")
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=8)
            achados = []
            for linha in r.stdout.splitlines():
                nome, _, args = linha.partition("|")
                scripts = re.findall(r"[\w.-]+\.(?:py|mp4)\b", args)
                if scripts and "estudio.py" not in scripts:
                    achados.append(f"{nome} → {scripts[-1]}")
            _procs[1] = achados
        except Exception:
            _procs[1] = []
    return _procs[1]


def arquivos():
    """Arquivos do projeto criados ou alterados nas últimas 3 horas."""
    achados = []
    for pasta in (PROJ, BIN, OUT):
        for f in list(pasta.glob("*")) + list(pasta.glob("*/*")):
            t = mtime(f)
            if f.is_file() and time.time() - t < 3 * 3600 and f.suffix != ".pyc":
                achados.append((t, f.relative_to(SHARED).as_posix()))
    achados.sort(reverse=True)
    return [[time.strftime("%H:%M:%S", time.localtime(t)), n] for t, n in achados[:60]]


def terminal():
    saida = []
    for f in sorted(PROJ.glob("*.log"), key=mtime, reverse=True)[:4]:
        try:
            with f.open("rb") as fh:
                fh.seek(max(0, f.stat().st_size - 6000))
                linhas = fh.read().decode("utf-8", "ignore").splitlines()
        except OSError:
            continue
        linhas = [x[:200] for x in linhas if x.strip() and "modules in" not in x and "token" not in x.lower()]
        saida.append({"nome": f.name, "hora": time.strftime("%H:%M:%S", time.localtime(mtime(f))), "linhas": linhas[-12:]})
    return saida


def geracao():
    """Imagens do vídeo completo (shots.json): quantas já saíram e a última."""
    nomes = []
    for b, key, _, _ in read_json(PROJ / "shots.json", []):
        s4 = key.startswith("s4")
        nome = key if s4 else f"{b:02d}{key}"
        if not s4: nomes += [f"v_{nome}_{s}.png" for s in range(3)]
        nomes += [f"h_{nome}_{s}.png" for s in range(2)]
    feitas = [p for p in (PROJ / "cand" / n for n in nomes) if p.is_file() and time.time() - mtime(p) > 3]
    if not nomes: return None
    feitas.sort(key=mtime, reverse=True)
    return {"feitas": len(feitas), "total": len(nomes),
            "ultima": link(feitas[0]) if feitas else None,
            "recentes": [{"nome": p.stem, "url": link(p)} for p in feitas[:40]]}


def status():
    now = time.time()
    prompts = read_json(PROJ / "cenas.json", [])
    blocos = read_json(PROJ / "blocos.json", [])
    words = read_json(PROJ / "words.json", {})
    ready = lambda p: p.is_file() and now - mtime(p) > 3  # recém-criado pode estar incompleto
    cenas, eventos = [], []
    for i, prompt in enumerate(prompts):
        c = {"prompt": prompt}
        for o in "vh":
            p = PROJ / "img" / f"{o}{i:02d}.png"
            c[o] = link(p) if ready(p) else None
            if c[o]:
                eventos.append([mtime(p), f"Imagem {'em pé' if o == 'v' else 'deitada'} da cena {i + 1} gerada"])
        cenas.append(c)
    partes = []
    for n, b in enumerate(blocos, 1):
        p = PROJ / "voz" / f"v{n:02d}.mp3"
        w = words.get(str(n), {})
        partes.append({"texto": b[0], "ref": b[1], "titulo": b[2] or "Abertura", "dur": w.get("dur") or 12,
                       "words": w.get("asr", []), "voz": link(p) if ready(p) else None})
        if p.is_file(): eventos.append([mtime(p), f"Narração parte {n} salva"])
    inicio = mtime(PROJ / "cenas.json")
    videos = []
    for d in (PROJ, PROJ / "anim", PROJ / "proto", OUT):
        videos += [p for p in d.glob("*.mp4")
                   if inicio and mtime(p) > inicio and "raw" not in p.name and now - mtime(p) > 15]
    videos.sort(key=mtime, reverse=True)
    eventos += [[mtime(p), f"Vídeo {p.name} renderizado"] for p in videos]
    for sub, nome in (("cand", "Nova cena testada"), ("depth", "Profundidade calculada"), ("clips", "Animação por IA pronta")):
        eventos += [[mtime(p), f"{nome}: {p.stem}"] for p in (PROJ / sub).glob("*") if p.is_file()]
    for f in PROJ.glob("*.log"):
        if now - mtime(f) < 120:
            ls = [x.strip() for x in f.read_text(errors="replace").splitlines()[-30:] if x.startswith(("ok", "quadro", "DONE", "C:")) or "%" in x]
            if ls: eventos.append([mtime(f), f"{f.stem}: {ls[-1][-60:]}"])
    eventos.sort(reverse=True)
    imgs = sorted((p for p in (PROJ / "img").glob("*.png") if re.fullmatch(r"[vh]\d+", p.stem) and ready(p)), key=mtime)
    ult = [mtime(p) for p in imgs[-8:]]
    ultima = None
    if imgs:
        n = imgs[-1].stem
        ultima = {"o": n[0], "i": int(n[1:]), "ha": int(now - mtime(imgs[-1]))}
    return {"geracao": geracao(), "programas": programas(),"arquivos": arquivos(), "logs": terminal(), "cenas": cenas, "partes": partes, "ultima": ultima, "gpu": gpu(), "download": download(),
            "ritmo": (ult[-1] - ult[0]) / (len(ult) - 1) if len(ult) > 1 else None,
            "videos": [{"nome": p.name, "url": link(p)} for p in videos[:12]],
            "eventos": [[time.strftime("%H:%M:%S", time.localtime(t)), x] for t, x in eventos[:7]]}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, kind, body, extra=()):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in extra: self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            if self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
                return self.send(403, "text/plain", b"no")
            u = urlparse(self.path)
            if u.path == "/":
                return self.send(200, "text/html; charset=utf-8", (BIN / "estudio.html").read_bytes())
            if u.path == "/api":
                return self.send(200, "application/json", json.dumps(status()).encode())
            f = (SHARED / parse_qs(u.query).get("p", [""])[0]).resolve()
            if (u.path != "/f" or not any(r in f.parents for r in (PROJ, OUT))
                    or f.suffix.lower() not in TYPES or not f.is_file()):
                return self.send(404, "text/plain", b"nao encontrado")
            kind, size = TYPES[f.suffix.lower()], f.stat().st_size
            rng = self.headers.get("Range", "")
            a, b = 0, size - 1
            if rng.startswith("bytes="):
                x, _, y = rng[6:].partition("-")
                a = int(x or 0)
                b = min(int(y or size - 1), size - 1, a + 4_000_000)
            with f.open("rb") as fh:
                fh.seek(a)
                data = fh.read(b - a + 1)
            if rng.startswith("bytes="):
                return self.send(206, kind, data, [("Content-Range", f"bytes {a}-{b}/{size}"), ("Accept-Ranges", "bytes")])
            self.send(200, kind, data)
        except (ConnectionError, OSError, ValueError):
            pass


class Server(ThreadingHTTPServer):
    allow_reuse_address = False


if __name__ == "__main__":
    abrir = "--sem-abrir" not in sys.argv
    try: srv = Server(("127.0.0.1", PORT), H)
    except OSError:
        if abrir: webbrowser.open(URL)  # já está ligado
    else:
        if abrir: webbrowser.open(URL)
        srv.serve_forever()
