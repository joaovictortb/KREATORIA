"""Painel local ao vivo. Só escuta em 127.0.0.1 e só lê as pastas do projeto.
Tudo na tela vem de arquivos reais; o que não tem registro aparece como pendente."""
import json, subprocess, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, quote

SHARED = Path(__file__).resolve().parent.parent
PROJ = SHARED / "video" / "jose-v3"
OUT = SHARED / "frameforge-projects" / "jose-egito" / "out"
PORT = 8766  # 8765 ainda está ocupada pelo painel antigo
URL = f"http://127.0.0.1:{PORT}/"
TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".mp4": "video/mp4", ".mp3": "audio/mpeg"}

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

def status():
    prompts = read_json(PROJ / "cenas.json", [])
    blocos = read_json(PROJ / "blocos.json", [])
    cenas = []
    for i in range(len(prompts)):
        b = blocos[i // 2] if i // 2 < len(blocos) else ["", "", ""]
        c = {"texto": b[0], "ref": b[1], "titulo": b[2]}
        for o in "vh":
            p = PROJ / "img" / f"{o}{i:02d}.png"
            # imagem com menos de 3s ainda pode estar sendo gravada
            c[o] = link(p) if p.is_file() and time.time() - mtime(p) > 3 else None
        cenas.append(c)
    imgs = sorted((p for p in (PROJ / "img").glob("*.png") if time.time() - mtime(p) > 3), key=mtime)
    ritmo = None
    ult = [mtime(p) for p in imgs[-8:]]
    if len(ult) > 1: ritmo = (ult[-1] - ult[0]) / (len(ult) - 1)
    ultima = None
    if imgs:
        n = imgs[-1].stem
        ultima = {"o": n[0], "i": int(n[1:]), "ha": int(time.time() - mtime(imgs[-1]))}
    inicio = mtime(PROJ / "cenas.json")
    videos = [p for d in (PROJ, OUT) for p in d.glob("*.mp4")
              if inicio and mtime(p) > inicio and "raw" not in p.name and time.time() - mtime(p) > 25]
    vozes = sorted((PROJ / "voz").glob("*.mp3"))
    return {"cenas": cenas, "ultima": ultima, "ritmo": ritmo, "gpu": gpu(),
            "voz": len(vozes), "blocos": len(blocos), "vozes": [link(p) for p in vozes],
            "videos": [{"nome": p.name, "url": link(p)} for p in sorted(videos, key=mtime, reverse=True)],
            "hora": time.strftime("%H:%M:%S")}

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>José do Egito · ao vivo</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0f0d0a;color:#f3ead8;font:15px system-ui;padding:24px;max-width:1300px;margin:auto}
h1{margin:0;font-size:28px;color:#f0c466}.sub{color:#a89a7e}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:18px 0}
.card{background:#1b1711;border:1px solid #33291b;border-radius:12px;padding:14px}
.card.on{border-color:#f0c466;box-shadow:0 0 18px #f0c46644}.card.ok{border-color:#4e8f52}
.card b{display:block;font-size:24px;margin:6px 0}.bar{height:8px;background:#33291b;border-radius:4px;overflow:hidden}
.bar i{display:block;height:100%;background:#f0c466;transition:width .5s}.ok .bar i{background:#5cb462}
.now{display:flex;gap:20px;flex-wrap:wrap;background:#1b1711;border-radius:14px;padding:16px}
.now img{max-height:62vh;max-width:100%;border-radius:10px}.now div{flex:1;min-width:260px}
.fala{font:22px/1.5 Georgia,serif}.ref{color:#f0c466}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px}
.t{aspect-ratio:2/3;background:#1b1711;border-radius:8px;display:flex;align-items:center;justify-content:center;color:#6d604a;overflow:hidden;cursor:pointer;position:relative}
.h .t{aspect-ratio:16/9}.h{grid-template-columns:repeat(auto-fill,minmax(210px,1fr))}.t img{width:100%;height:100%;object-fit:cover}
button,a.btn{background:#1b1711;color:#f3ead8;border:1px solid #4a3c26;border-radius:8px;padding:8px 14px;cursor:pointer;text-decoration:none;display:inline-block;margin:0 6px 6px 0}
button.sel{background:#f0c466;color:#000}video{height:360px;max-width:100%;border-radius:10px;margin-right:10px}
</style>
<h1>José do Egito</h1><div class=sub id=topo>Carregando...</div>
<div class=cards id=cards></div>
<div class=now><img id=big><div><div class=sub id=qual></div><h2 id=tit></h2><p class=fala id=fala></p><p class=ref id=ref></p><div id=gpu class=sub></div></div></div>
<h3>Todas as cenas</h3><button id=bv>Vertical (Reels/Shorts)</button><button id=bh>Deitado (YouTube)</button><div class=grid id=grid></div>
<h3>Ouvir a narração nova</h3><audio id=au controls></audio><div id=vz></div>
<h3>Vídeos novos prontos</h3><div id=vids></div>
<p class=sub>As postagens (YouTube, Facebook, Instagram) não aparecem aqui: o aviso chega na conversa.</p>
<script>
const $=id=>document.getElementById(id);let d,ori="v",pick=null,keys={};
const set=(k,html)=>{if(keys[k]!==html){keys[k]=html;$(k).innerHTML=html}};
const card=(nome,n,t,on)=>{const ok=t&&n>=t;return `<div class="card ${ok?"ok":on?"on":""}">${ok?"✅":on?"⏳":"⬜"} ${nome}<b>${n} / ${t}</b><div class=bar><i style="width:${t?100*n/t:0}%"></i></div></div>`};
function draw(){
const total=d.cenas.length,nv=d.cenas.filter(c=>c.v).length,nh=d.cenas.filter(c=>c.h).length;
const gerando=nv+nh<2*total&&d.ultima&&d.ultima.ha<120;
let agora=gerando?"🎨 Gerando imagens agora":nv+nh<2*total?"⏸ Geração de imagens parada":d.videos.length==0?"🎬 Imagens prontas, falta o vídeo montado":"✅ Vídeo montado";
if(gerando&&d.ritmo)agora+=" · faltam cerca de "+Math.max(1,Math.ceil((2*total-nv-nh)*d.ritmo/60))+" min de imagens";
$("topo").textContent=agora+" · atualizado "+d.hora;
set("cards",card("Narração",d.voz,d.blocos,false)+card("Imagens verticais",nv,total,gerando&&nv<total)+card("Imagens deitadas",nh,total,gerando&&nv==total)+card("Vídeos montados",Math.min(d.videos.length,2),2,false));
const s=pick||d.ultima;if(s){const c=d.cenas[s.i];if(c&&c[s.o]){if($("big").getAttribute("src")!==c[s.o])$("big").src=c[s.o];
$("qual").textContent=(pick?"Cena escolhida: ":"Última imagem gerada: cena ")+(s.i+1)+" de "+total;
$("tit").textContent=c.titulo||"Abertura";$("fala").textContent="“"+c.texto+"”";$("ref").textContent=c.ref}}
$("gpu").textContent=d.gpu?`Placa de vídeo: ${d.gpu.uso}% em uso · ${(d.gpu.mem/1024).toFixed(1)} de ${(d.gpu.total/1024).toFixed(1)} GB · ${d.gpu.temp} °C`:"";
$("bv").className=ori=="v"?"sel":"";$("bh").className=ori=="h"?"sel":"";$("grid").className="grid "+(ori=="h"?"h":"");
set("grid",d.cenas.map((c,i)=>`<div class=t data-i=${i}>${c[ori]?`<img src="${c[ori]}">`:i+1}</div>`).join(""));
set("vz",d.vozes.map((u,i)=>`<button data-a="${u}">Parte ${i+1}</button>`).join(""));
set("vids",d.videos.map(v=>`<video controls preload=metadata src="${v.url}"></video>`).join("")||"<span class=sub>Nenhum ainda.</span>");
}
document.onclick=e=>{const t=e.target.closest(".t"),b=e.target.closest("button");
if(t&&d.cenas[t.dataset.i][ori]){pick={o:ori,i:+t.dataset.i};scrollTo({top:0,behavior:"smooth"})}
else if(b&&b.id=="bv"){ori="v";pick=null}else if(b&&b.id=="bh"){ori="h";pick=null}
else if(b&&b.dataset.a){$("au").src=b.dataset.a;$("au").play()}else return;draw()};
async function tick(){try{d=await(await fetch("/api")).json();draw()}catch(e){$("topo").textContent="Painel desligado. Abra o 'Ver ao vivo' de novo."}setTimeout(tick,3000)}tick();
</script>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, kind, body, extra=()):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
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
            f = (SHARED / parse_qs(u.query).get("p", [""])[0]).resolve()
            ok = any(r in f.parents for r in (PROJ, OUT))
            if u.path != "/f" or not ok or f.suffix.lower() not in TYPES or not f.is_file():
                return self.send(404, "text/plain", b"nao encontrado")
            kind, size = TYPES[f.suffix.lower()], f.stat().st_size
            rng = self.headers.get("Range", "")
            a, b = 0, size - 1
            if rng.startswith("bytes="):
                x, _, y = rng[6:].partition("-")
                a = int(x or 0); b = min(int(y or size - 1), size - 1, a + 4_000_000)
            with f.open("rb") as fh:
                fh.seek(a); data = fh.read(b - a + 1)
            if rng.startswith("bytes="):
                return self.send(206, kind, data, [("Content-Range", f"bytes {a}-{b}/{size}"), ("Accept-Ranges", "bytes")])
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
