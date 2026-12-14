"""Painel dos agentes ao vivo. Só escuta em 127.0.0.1, só lê a pasta compartilhada, não usa IA nem token."""
import json, re, subprocess, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs, quote

BIN = Path(__file__).resolve().parent
sys.path.append(str(BIN))  # necessário com "python -I"
import painel_status

SHARED = BIN.parent
PORT = 8768
URL = f"http://127.0.0.1:{PORT}/"
AGENTES = ("maestro", "studio")
TAREFAS = ("39", "40", "41")
MIDIA = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".mp3": "audio/mpeg",
         ".wav": "audio/wav", ".mp4": "video/mp4"}
IMAGENS = (".png", ".jpg", ".webp")
RAIZES = ("video", "frameforge-projects", "imagens")  # únicas pastas cujos arquivos o painel entrega
# Séries do canal Reencontro em Família, geradas pelo @studio fora da pasta compartilhada.
REENCONTRO = SHARED.parent / "studio-1445b283" / "reencontro"
PREFIXO = "reencontro/"
IGNORAR = {"tmp", "work", "__pycache__", "scripts", "ref"}
OCULTAR_VIDEOS = {"seg", "tmp"}  # trechos intermediários da montagem
SENSIVEL = re.compile(r"token|secret|senha|password|passwd|api[_-]?key|authorization|bearer|cookie", re.I)
SEM_SINAL = 15 * 60
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# (começo do nome do programa ou script, o que ele faz)
FUNCOES = (("gen", "Gerando imagens"), ("img", "Gerando imagens"),("ltx", "Animando cenas"), ("depth", "Calculando profundidade"),
           ("voz", "Gerando voz"), ("transcribe", "Conferindo a narração"), ("render", "Editando o vídeo"),
           ("make", "Editando o vídeo"), ("ffmpeg", "Editando o vídeo"), ("sd", "Gerando imagens"))


def mtime(p):
    try: return p.stat().st_mtime
    except OSError: return 0


def link(p, shared, reencontro=REENCONTRO):
    if p.is_relative_to(reencontro):
        return "/f?r=reencontro&p=" + quote(p.relative_to(reencontro).as_posix()) + f"&t={int(mtime(p))}"
    return "/f?p=" + quote(p.relative_to(shared).as_posix()) + f"&t={int(mtime(p))}"


def pasta_do_projeto(shared, nome, reencontro=REENCONTRO):
    if nome.startswith(PREFIXO):
        return reencontro / nome[len(PREFIXO):]
    return shared / "video" / nome


def projetos_reencontro(reencontro=REENCONTRO):
    """Cada série vira um projeto; séries em partes (p1, p2...) viram um projeto por parte."""
    try: series = [d for d in reencontro.iterdir() if d.is_dir() and d.name not in IGNORAR]
    except OSError: return []
    achados = []
    for serie in series:
        partes = [p for p in serie.iterdir() if p.is_dir() and re.fullmatch(r"p\d+", p.name)]
        for pasta in partes or [serie]:
            achados.append(PREFIXO + pasta.relative_to(reencontro).as_posix())
    return achados


def arquivos_do_projeto(pasta):
    return [p for p in list(pasta.glob("*")) + list(pasta.glob("*/*")) if p.is_file()]


def ultimas_linhas(arquivo, quantas):
    try:
        with arquivo.open("rb") as fh:
            fh.seek(max(0, arquivo.stat().st_size - 6000))
            texto = fh.read().decode("utf-8", "replace")
    except OSError:
        return []
    return [x.strip()[:200] for x in texto.splitlines() if x.strip() and not SENSIVEL.search(x)][-quantas:]


def projetos(shared, reencontro=REENCONTRO):
    """Projetos de vídeo, o mexido por último primeiro."""
    nomes = [p.name for p in (shared / "video").glob("*") if p.is_dir()] + projetos_reencontro(reencontro)
    achados = [(max(map(mtime, arquivos_do_projeto(pasta_do_projeto(shared, n, reencontro))), default=0), n)
               for n in nomes]
    return [nome for _, nome in sorted(achados, reverse=True)]


def midias(shared, projeto, reencontro=REENCONTRO):
    """Imagens, vozes, vídeos e registros de um projeto."""
    raiz = pasta_do_projeto(shared, projeto, reencontro)
    arqs = sorted(arquivos_do_projeto(raiz), key=mtime, reverse=True)
    prontos = [p for p in arqs if time.time() - mtime(p) > 3]  # recém-criado pode estar incompleto
    item = lambda p: {"nome": p.relative_to(raiz).as_posix(), "url": link(p, shared, reencontro), "quando": mtime(p)}
    imagens = [p for p in prontos if p.suffix.lower() in IMAGENS and p.parent.name in ("img", "cand")]
    vozes = [p for p in prontos if p.suffix.lower() in (".mp3", ".wav") and p.parent.name == "voz"]
    videos = [p for p in prontos if p.suffix.lower() == ".mp4" and p.parent.name not in OCULTAR_VIDEOS]
    return {"nome": projeto,
            "imagens": [item(p) for p in imagens[:60]], "totalImagens": len(imagens),
            "vozes": [item(p) for p in vozes[:40]], "totalVozes": len(vozes),
            "videos": [item(p) for p in videos[:8]],
            "logs": [{"nome": p.name, "quando": mtime(p), "linhas": ultimas_linhas(p, 8)}
                     for p in [a for a in arqs if a.suffix == ".log"][:4]]}


def agentes(pasta, agora):
    nomes = list(AGENTES)
    nomes += sorted({a.stem.removeprefix("agente-") for a in pasta.glob("agente-*.json")} - set(nomes))
    saida = []
    for nome in nomes:
        d = painel_status.ler(pasta / f"agente-{nome}.json", {})
        if not d: estado_agente = "sem_registro"
        elif not d.get("trabalhando"): estado_agente = "parado"
        else: estado_agente = "sem_sinal" if agora - d.get("atualizado", 0) > SEM_SINAL else "trabalhando"
        saida.append({**d, "agente": nome, "estado": estado_agente})
    return saida


def publicados(shared, pasta):
    """O que os agentes registraram, mais as linhas publicadas do calendário."""
    registro = sorted(painel_status.ler(pasta / "publicados.json", []),
                      key=lambda x: x.get("quando", 0), reverse=True)
    try: linhas = (shared / "calendario.md").read_text(encoding="utf-8").splitlines()
    except OSError: linhas = []
    calendario = []
    for linha in linhas:
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        if len(c) != 9 or not any(s.startswith("publicado") for s in (c[5], c[7])):
            continue
        redes = [{"rede": rede, "link": url if url.startswith("https://") else ""}
                 for rede, situacao, url in (("Instagram", c[5], c[6]), ("Facebook", c[7], c[8]))
                 if situacao.startswith("publicado")]
        calendario.append({"data": c[0], "titulo": c[3], "redes": redes})
    return {"registro": registro[:20], "calendario": calendario[::-1]}


def tarefas(pasta):
    todas = painel_status.ler(pasta / "tarefas.json", {})
    numeros = list(TAREFAS) + sorted(set(todas) - set(TAREFAS), key=int)
    return [{"numero": n, **todas.get(n, {})} for n in numeros]


def funcao_de(programa):
    return next((f for prefixo, f in FUNCOES if programa.lower().startswith(prefixo)), None)


def dono_de(args):
    """Agente dono do programa, pelo nome da pasta dele (ex.: os-xilas\\studio-1445b283)."""
    m = re.search(r"os-xilas[\\/]([a-z0-9_]+)-[0-9a-f]{8}[\\/]", args, re.I)
    return m[1].lower() if m else ""


def ler_processos(saida):
    """Linhas "nome|início|comando". Só saem o script, a função, o dono e o início, nunca o comando."""
    achados = {}
    for linha in saida.splitlines():
        nome, _, resto = linha.partition("|")
        inicio, _, args = resto.partition("|")
        scripts = re.findall(r"([\w.-]+\.py)\b", args)
        alvo = scripts[-1] if nome.lower().startswith("python") and scripts else nome
        agente = dono_de(args)
        funcao = funcao_de(alvo) or ("Rodando um programa" if agente and alvo != nome else None)
        if not funcao or not inicio.isdigit():
            continue
        p = achados.setdefault((agente, alvo), {"funcao": funcao, "programa": alvo,
                                                "agente": agente, "desde": int(inicio)})
        p["desde"] = min(p["desde"], int(inicio))  # o mesmo script pode aparecer em dois processos
    return list(achados.values())


def rodar(comando):
    try:
        return subprocess.run(comando, capture_output=True, text=True, errors="replace", timeout=10,
                              creationflags=SEM_JANELA).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def ler_gpu(saida):
    try: uso, usada, total, temp = [int(x) for x in saida.splitlines()[0].split(",")]
    except (IndexError, ValueError): return None
    return {"uso": uso, "mem": usada, "total": total, "temp": temp}


maquina = {"processos": [], "gpu": None}


def vigiar_maquina():
    """Atualiza processos e placa de vídeo em segundo plano, sem atrasar a página."""
    filtro = "Name like 'python%' or Name like 'ffmpeg%' or Name like 'sd%.exe'"
    cmd = (f"Get-CimInstance Win32_Process -Filter \"{filtro}\" | ForEach-Object "
           "{ $_.Name + '|' + ([DateTimeOffset]$_.CreationDate).ToUnixTimeSeconds() + '|' + $_.CommandLine }")
    while True:
        maquina.update(
            processos=ler_processos(rodar(["powershell", "-NoProfile", "-Command", cmd])),
            gpu=ler_gpu(rodar(["nvidia-smi", "--format=csv,noheader,nounits",
                               "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu"])))
        time.sleep(5)


def estado(escolhido="", shared=SHARED):
    pasta, agora = shared / "status", time.time()
    nomes = projetos(shared)
    atual = escolhido if escolhido in nomes else (nomes[0] if nomes else "")
    equipe = agentes(pasta, agora)
    citados = {a.get("projeto") for a in equipe} | {atual}
    recado = None
    avisos = sorted((shared / "video").glob("*/agora.log"), key=mtime)
    if avisos:
        recado = {"quando": mtime(avisos[-1]), "projeto": avisos[-1].parent.name,
                  "linhas": ultimas_linhas(avisos[-1], 5)}
    return {"agora": agora, "agentes": equipe, "tarefas": tarefas(pasta), "publicados": publicados(shared, pasta),
            "projetos": nomes, "atual": atual, "midias": {n: midias(shared, n) for n in citados if n in nomes},
            "recado": recado}


def arquivo_permitido(relativo, shared=SHARED, fonte="", reencontro=REENCONTRO):
    try:
        if fonte == "reencontro":
            base = reencontro.resolve()
            f = (base / relativo).resolve()
            dentro = base in f.parents
            return f if dentro and f.suffix.lower() in MIDIA and f.is_file() else None
        f = (shared / relativo).resolve()
        dentro = any((shared / r).resolve() in f.parents for r in RAIZES)
        return f if dentro and f.suffix.lower() in MIDIA and f.is_file() else None
    except (OSError, ValueError):
        return None


def intervalo(cabecalho, tamanho):
    """(início, fim) do pedido parcial; None se não houver ou for inválido."""
    m = re.fullmatch(r"bytes=(\d*)-(\d*)", cabecalho)
    if not m or not any(m.groups()): return None
    if m[1]: a, b = int(m[1]), int(m[2] or tamanho - 1)
    else: a, b = max(0, tamanho - int(m[2])), tamanho - 1
    b = min(b, tamanho - 1)
    return (a, b) if a <= b else None


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, code, kind, body, extra=()):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in extra: self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        try:
            if self.headers.get("Host") not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
                return self.send(403, "text/plain", b"no")
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if u.path == "/":
                return self.send(200, "text/html; charset=utf-8", (BIN / "painel_agentes.html").read_bytes())
            if u.path == "/api":
                dados = {**estado(q.get("projeto", [""])[0]), "maquina": maquina}
                return self.send(200, "application/json", json.dumps(dados).encode())
            f = arquivo_permitido(q.get("p", [""])[0], fonte=q.get("r", [""])[0]) if u.path == "/f" else None
            if not f: return self.send(404, "text/plain", b"nao encontrado")
            self.send_media(f)
        except ConnectionError:
            pass  # o navegador fechou antes da resposta

    def send_media(self, f):
        kind, tamanho = MIDIA[f.suffix.lower()], f.stat().st_size
        faixa = intervalo(self.headers.get("Range", ""), tamanho)
        if not faixa: return self.send(200, kind, f.read_bytes())
        a, b = faixa[0], min(faixa[1], faixa[0] + 4_000_000)
        with f.open("rb") as fh:
            fh.seek(a)
            dados = fh.read(b - a + 1)
        self.send(206, kind, dados, [("Content-Range", f"bytes {a}-{b}/{tamanho}"), ("Accept-Ranges", "bytes")])


class Server(ThreadingHTTPServer):
    allow_reuse_address = False


if __name__ == "__main__":
    abrir = "--sem-abrir" not in sys.argv
    try: servidor = Server(("127.0.0.1", PORT), H)
    except OSError: servidor = None  # já está ligado
    if abrir: webbrowser.open(URL)
    if servidor:
        threading.Thread(target=vigiar_maquina, daemon=True).start()
        servidor.serve_forever()
