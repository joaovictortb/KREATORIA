"""Painel local: mostra em tempo real o que está sendo gerado em shared/video.
Só escuta em 127.0.0.1 e só serve imagens e vídeos dessa pasta."""
import json, os, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, quote

ROOT = (Path(__file__).resolve().parent.parent / "video").resolve()
PORT = 8765
URL = f"http://127.0.0.1:{PORT}/"
IMG = {".png", ".jpg", ".jpeg", ".webp"}
TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".mp4": "video/mp4"}

PAGE = """<!doctype html><meta charset=utf-8><title>Ao vivo</title>
<style>body{background:#111;color:#eee;font:16px system-ui;margin:20px}img,video{border-radius:8px}
#big img{max-height:60vh;max-width:100%}#grid img{height:150px;margin:4px;cursor:pointer}
pre{background:#000;padding:10px;white-space:pre-wrap}progress{width:100%;height:14px}</style>
<h2 id=t>Carregando...</h2><div id=s></div><progress id=p max=1 value=0></progress>
<h3>Última imagem</h3><div id=big></div><h3>Anteriores</h3><div id=grid></div>
<h3>Vídeos prontos</h3><div id=v></div><h3>Registro</h3><pre id=l></pre>
<script>
let last="",vids="";
async function tick(){try{const d=await(await fetch("/api")).json();
t.textContent="Projeto: "+d.projeto;
s.textContent=(d.total?d.feitas+" de "+d.total+" imagens":d.feitas+" imagens")+" · última mudança há "+d.parado+"s";
p.max=d.total||1;p.value=d.total?d.feitas:0;
const k=d.imagens.join();if(k!==last){last=k;
big.innerHTML=d.imagens[0]?'<img src="'+d.imagens[0]+'">':"";
grid.innerHTML=d.imagens.slice(1).map(u=>'<a href="'+u+'" target=_blank><img src="'+u+'"></a>').join("")}
const j=d.videos.join();if(j!==vids){vids=j;v.innerHTML=d.videos.map(u=>'<video controls preload=metadata height=280 src="'+u+'"></video> ').join("")}
l.textContent=d.log}catch(e){t.textContent="Painel desligado. Abra o 'Ver ao vivo' de novo."}
setTimeout(tick,3000)}tick()
</script>"""

def mtime(p):
    try: return p.stat().st_mtime
    except OSError: return 0

def link(p):
    return "/f?p=" + quote(p.relative_to(ROOT).as_posix()) + f"&t={int(mtime(p))}"

def status():
    files = [p for p in ROOT.rglob("*") if p.is_file()]
    if not files:
        return {"projeto": "nenhum", "feitas": 0, "total": 0, "parado": 0, "imagens": [], "videos": [], "log": ""}
    newest = max(files, key=mtime)
    proj = ROOT / newest.relative_to(ROOT).parts[0]
    if not proj.is_dir(): proj = ROOT
    mine = sorted((p for p in files if proj in p.parents), key=mtime, reverse=True)
    imgs = [p for p in mine if p.suffix.lower() in IMG]
    made = [p for p in imgs if p.parent.name == "img"]
    total = 0
    try: total = 2 * len(json.loads((proj / "cenas.json").read_text(encoding="utf-8")))
    except (OSError, ValueError): pass
    log = ""
    logs = [p for p in mine if p.suffix == ".log"]
    if logs:
        lines = logs[0].read_text(encoding="utf-8", errors="replace").splitlines()
        log = "\n".join([x for x in lines if "AutoencoderKL" not in x][-8:])
    return {"projeto": proj.name, "feitas": len(made), "total": total,
            "parado": int(time.time() - mtime(newest)),
            "imagens": [link(p) for p in imgs[:30]],
            "videos": [link(p) for p in mine if p.suffix.lower() == ".mp4"][:6], "log": log}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, kind, body, extra=()):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        for k, val in extra: self.send_header(k, val)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            if self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
                return self.send(403, "text/plain", b"no")
            u = urlparse(self.path)
            if u.path == "/":
                return self.send(200, "text/html; charset=utf-8", PAGE.encode())
            if u.path == "/api":
                return self.send(200, "application/json", json.dumps(status()).encode())
            f = (ROOT / parse_qs(u.query).get("p", [""])[0]).resolve()
            if u.path != "/f" or ROOT not in f.parents or f.suffix.lower() not in TYPES or not f.is_file():
                return self.send(404, "text/plain", b"nao encontrado")
            data, kind = f.read_bytes(), TYPES[f.suffix.lower()]
            rng = self.headers.get("Range", "")
            if rng.startswith("bytes="):
                a, _, b = rng[6:].partition("-")
                a = int(a or 0); b = min(int(b or len(data) - 1), len(data) - 1)
                return self.send(206, kind, data[a:b + 1], [("Content-Range", f"bytes {a}-{b}/{len(data)}"), ("Accept-Ranges", "bytes")])
            self.send(200, kind, data)
        except (ConnectionError, OSError, ValueError):
            pass

class Server(ThreadingHTTPServer):
    allow_reuse_address = False

if __name__ == "__main__":
    try: srv = Server(("127.0.0.1", PORT), H)
    except OSError: webbrowser.open(URL)  # já está ligado
    else:
        webbrowser.open(URL)
        srv.serve_forever()
