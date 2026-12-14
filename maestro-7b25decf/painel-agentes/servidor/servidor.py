"""Servidor do painel ao vivo: só em 127.0.0.1, entrega o front (web/dist) e empurra o estado por SSE."""
import json, mimetypes, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))  # necessário com "python -I"
from coletor import Coletor

PORTA = int(os.environ.get("PAINEL_PORTA", "8768"))
DIST = AQUI.parent / "web" / "dist"
coletor = Coletor()
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def enviar(self, codigo, tipo, corpo, extra=()):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        try:
            if self.headers.get("Host") not in (f"127.0.0.1:{PORTA}", f"localhost:{PORTA}"):
                return self.enviar(403, "text/plain", b"so local")
            u = urlparse(self.path)
            if u.path == "/eventos":
                return self.sse()
            if u.path == "/saude":
                velho = time.time() - coletor.coletado_em
                return self.enviar(200 if velho < 15 else 503, "application/json",
                                   json.dumps({"coletadoHa": round(velho, 1)}).encode())
            if u.path == "/estado":
                return self.enviar(200, "application/json", self.pacote().encode())
            if u.path == "/arquivo":
                caminho = coletor.caminho_arquivo(parse_qs(u.query).get("id", [""])[0])
                if not caminho:
                    return self.enviar(404, "text/plain", b"nao encontrado")
                tipo = mimetypes.guess_type(caminho)[0] or "application/octet-stream"
                return self.enviar(200, tipo, Path(caminho).read_bytes(), [("Cache-Control", "max-age=60")])
            return self.estatico(u.path)
        except (ConnectionError, OSError):
            pass

    def estatico(self, caminho):
        alvo = (DIST / caminho.lstrip("/")).resolve() if caminho != "/" else DIST / "index.html"
        if DIST.resolve() not in alvo.parents and alvo != DIST / "index.html":
            return self.enviar(404, "text/plain", b"nao encontrado")
        if not alvo.is_file():
            if not (DIST / "index.html").is_file():
                return self.enviar(503, "text/plain; charset=utf-8", "Front ainda não compilado (npm run build).".encode())
            alvo = DIST / "index.html"
        tipo = mimetypes.guess_type(str(alvo))[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo.endswith("javascript"):
            tipo += "; charset=utf-8"
        self.enviar(200, tipo, alvo.read_bytes())

    def pacote(self):
        with coletor.trava:
            return json.dumps({"servidor": time.time(), "coletadoEm": coletor.coletado_em,
                               "versao": coletor.versao, **coletor.estado}, ensure_ascii=False, default=str)

    def sse(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        self.wfile.write(b"retry: 2000\n\n")
        enviada, ultima_batida = -1, 0
        while True:
            with coletor.mudou:
                if coletor.versao == enviada:
                    coletor.mudou.wait(timeout=1.0)
                versao = coletor.versao
            agora = time.time()
            if versao != enviada:
                self.wfile.write(b"event: estado\ndata: " + self.pacote().encode("utf-8") + b"\n\n")
                enviada, ultima_batida = versao, agora
            elif agora - ultima_batida >= 1:
                batida = json.dumps({"servidor": agora, "coletadoEm": coletor.coletado_em})
                self.wfile.write(f"event: batida\ndata: {batida}\n\n".encode())
                ultima_batida = agora
            self.wfile.flush()


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False


def main():
    servidor = Servidor(("127.0.0.1", PORTA), H)  # falha se a porta estiver ocupada: o vigia tenta de novo
    threading.Thread(target=coletor.rodar, daemon=True).start()
    servidor.serve_forever()


if __name__ == "__main__":
    main()
