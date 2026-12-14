"""Coletor do painel ao vivo: descobre sozinho o que cada agente está fazendo.

Fontes (só leitura, nada depende de o agente registrar):
  1. Sessões: o processo claude.exe aberto na pasta do agente.
  2. Log da sessão (~/.claude/projects/*/*.jsonl): só o nome da ferramenta e a descrição curta da ação.
  3. Processos (scripts, ffmpeg, sd...) na pasta dos agentes ou na compartilhada, com o código de saída
     real: o coletor segura um handle do processo e lê o código quando ele fecha.
  4. Logs de cada trabalho (redirecionamento "> x.log" ou *.log na pasta do script) e arquivos gerados.
  5. O status antigo (shared/status/agente-*.json), quando o agente ainda registra, como recado extra.
Nunca envia linha de comando inteira, nem lê .env/credenciais; linhas com token/senha/chave são descartadas.
"""
import ctypes, hashlib, json, os, re, subprocess, threading, time
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

import psutil

RAIZ = Path(os.environ.get("PAINEL_RAIZ", r"C:\Users\João\agentes\os-xilas"))
SESSOES = Path(os.environ.get("PAINEL_SESSOES", str(Path.home() / ".claude" / "projects")))
DADOS = Path(__file__).resolve().parent.parent / "dados"

PASTA_AGENTE = re.compile(r"os-xilas[\\/]([a-z0-9_]+)-[0-9a-f]{8}(?=[\\/\"' ]|$)", re.I)
PASTA_SESSAO = re.compile(r"os-xilas-([a-z0-9_]+)-[0-9a-f]{8}$", re.I)
SENSIVEL = re.compile(r"token|secret|senha|password|passwd|api[_-]?key|_key\b|\bkey\b|authorization|bearer|"
                      r"cookie|credential|credencia|\.env\b|vault", re.I)
SEGREDO = re.compile(r"[A-Za-z0-9_\-+/=]{32,}")
SCRIPT = re.compile(r"([\w.\-]+\.(?:py|ps1|js|mjs|cjs|bat|cmd|sh))\b", re.I)
REDIRECIONA = re.compile(r"\d?>>?\s*\"?([^\"<>|&\s]+\.(?:log|txt))", re.I)
RUN_FILE = re.compile(r"^run-\d+\.(?:py|sh|js)$", re.I)

IGNORAR = {"claude.exe", "agentes-runner.exe", "chrome.exe", "agent-browser.exe", "conhost.exe",
           "msedgewebview2.exe", "crashpad_handler.exe"}
INVOLUCRO = {"cmd.exe", "bash.exe", "sh.exe", "powershell.exe", "pwsh.exe", "python3.exe", "py.exe", "env.exe"}
SCRIPTS_IGNORADOS = {"painel_agentes.py", "painel_novo.py", "ao_vivo.py", "estudio.py"}  # painéis antigos
MIDIA = {".png", ".jpg", ".jpeg", ".webp", ".mp4", ".mp3", ".wav", ".mov"}
IMAGEM = {".png", ".jpg", ".jpeg", ".webp"}
PULAR_PASTAS = {"__pycache__", ".git", "node_modules", "pylibs", "downloads", "browser", ".agentes", "models",
                "site-packages", "screenshots", "dist", ".venv", "venv"}

MOSTRAR_APOS = 1       # s rodando para aparecer em "Agora"
REGISTRAR_APOS = 5     # s de duração para entrar em "Terminou"/"Deu erro"
SESSAO_REGISTRA = 60   # s de sessão para entrar em "Terminou"
HISTORICO = 300

# (palavras no nome do script/rótulo, o que ele faz)
FUNCOES = (
    (("ltx", "anim", "wan2", "i2v", "svd"), "Animando cenas"),
    (("img", "imag", "sdxl", "genimg", "gerar_imagem", "flux", "sd-cli", "sd.exe", "comfy"), "Gerando imagens"),
    (("depth",), "Calculando profundidade"),
    (("tts", "voz", "narr", "voice", "speech"), "Gerando voz"),
    (("transcri", "whisper"), "Conferindo a narração"),
    (("render", "build", "make", "montar", "edit", "ffmpeg", "video", "reel", "legenda"), "Editando o vídeo"),
    (("publica", "post", "upload", "instagram", "facebook"), "Publicando"),
    (("npm", "vite", "node"), "Rodando Node"),
)

FERRAMENTAS = {
    "run_code": "Rodando código no computador", "start_task": "Iniciando tarefa longa", "task_status": "Conferindo tarefa longa",
    "comment_issue": "Comentando na tarefa", "update_issue": "Atualizando tarefa", "create_issue": "Criando tarefa",
    "list_issues": "Olhando as tarefas", "web_fetch": "Lendo página da web", "web_search": "Pesquisando na web",
    "send_dm": "Enviando mensagem", "post_message": "Postando no canal", "tell_agent": "Passando trabalho a outro agente",
    "ask_agent": "Perguntando a outro agente", "create_artifact": "Criando arquivo no Drive",
    "upload_file": "Enviando arquivo ao Drive", "search_context": "Consultando o histórico", "search_wiki": "Consultando a wiki",
    "remember": "Guardando na memória", "request_approval": "Pedindo aprovação", "ask_user": "Perguntando ao João",
    "post_update": "Dando notícia do andamento", "work_in_background": "Começando trabalho em segundo plano",
    "Read": "Lendo arquivo", "Write": "Escrevendo arquivo", "Edit": "Editando arquivo", "Grep": "Procurando nos arquivos",
    "Glob": "Procurando arquivos", "WebSearch": "Pesquisando na web", "WebFetch": "Lendo página da web",
    "TodoWrite": "Atualizando a lista de passos", "Task": "Delegando a um subagente", "ToolSearch": "Carregando ferramentas",
}


def limpar(texto, limite=160):
    """Texto seguro para a tela: sem linhas sensíveis, sem sequências com cara de segredo."""
    texto = str(texto or "").replace("\r", " ").strip()
    if not texto or SENSIVEL.search(texto):
        return ""
    return SEGREDO.sub("•••", texto)[:limite]


def funcao_de(*nomes):
    alvo = " ".join(n for n in nomes if n).lower()
    return next((f for chaves, f in FUNCOES if any(c in alvo for c in chaves)), None)


def progresso(linhas):
    """Percentual medido de verdade no log (tqdm '3/12', '45%|', '3 de 12'); None se não houver."""
    for linha in reversed(linhas):
        for pedaco in reversed(re.split(r"[\r\n]", linha)):
            m = re.search(r"(\d+)%\|", pedaco)
            if m and 0 <= int(m[1]) <= 100:
                return int(m[1])
            achados = re.findall(r"\b(\d+)\s*(?:/|\bde\b|\bof\b)\s*(\d+)\b", pedaco)
            for a, b in reversed(achados):
                a, b = int(a), int(b)
                if 0 < b <= 100000 and a <= b:
                    return round(100 * a / b)
    return None


def acao_de_ferramenta(nome, entrada):
    curto = nome.split("__")[-1] if nome.startswith("mcp__") else nome
    entrada = entrada if isinstance(entrada, dict) else {}
    if curto in ("Bash", "PowerShell"):
        return limpar(entrada.get("description")) or "Rodando comando"
    if curto in ("Read", "Write", "Edit") and entrada.get("file_path"):
        base = Path(str(entrada["file_path"])).name
        return f"{FERRAMENTAS[curto]}: {base}" if limpar(base) else FERRAMENTAS[curto]
    if curto.startswith("browser_"):
        return "Usando o navegador"
    if curto == "run_code" and entrada.get("why"):
        return "Rodando código no computador"
    return FERRAMENTAS.get(curto) or curto.replace("_", " ").capitalize()


def quando_iso(texto):
    try:
        return datetime.fromisoformat(str(texto).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


# --- Windows: código de saída de um processo que não é nosso filho -------------------------------
_k32 = ctypes.WinDLL("kernel32", use_last_error=True) if os.name == "nt" else None
if _k32:
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    _k32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    _k32.CloseHandle.argtypes = (wintypes.HANDLE,)


def abrir_handle(pid):
    return _k32.OpenProcess(0x1000, False, pid) if _k32 else None  # PROCESS_QUERY_LIMITED_INFORMATION


def codigo_saida(handle):
    """None enquanto roda; o código quando terminou."""
    if not handle:
        return None
    c = wintypes.DWORD()
    if not _k32.GetExitCodeProcess(handle, ctypes.byref(c)):
        return None
    return None if c.value == 259 else ctypes.c_int32(c.value).value  # 259 = STILL_ACTIVE


def fechar_handle(handle):
    if handle and _k32:
        _k32.CloseHandle(handle)


def ultimas_linhas(arquivo, quantas=8, bytes_=8000):
    try:
        with open(arquivo, "rb") as fh:
            fh.seek(max(0, os.path.getsize(arquivo) - bytes_))
            bruto = fh.read()
    except OSError:
        return []
    texto = bruto.decode("utf-8", "replace")
    if "�" in texto[3:]:  # o começo pode ter sido cortado no meio de um caractere pelo seek
        texto = bruto.decode("cp1252", "replace")  # saída do Python no Windows sem UTF-8
    linhas = []
    for bruta in texto.splitlines():
        # barras de progresso reescrevem a linha com \r: fica o último pedaço
        pedaco = [p for p in bruta.split("\r") if p.strip()]
        if pedaco:
            linhas.append(pedaco[-1].strip())
    return [l for l in (limpar(x, 200) for x in linhas) if l][-quantas:]


def tem_erro(linhas):
    return any(re.search(r"Traceback \(most recent call last\)|^\w*Error:|^Exception|FATAL|falhou", l) for l in linhas)


def mtime(p):
    try:
        return os.path.getmtime(p)
    except OSError:
        return 0


def varrer_midias(pasta, desde, profundidade=3):
    """Arquivos de mídia novos (mtime >= desde) dentro da pasta, sem entrar em pastas pesadas."""
    achados = []
    def andar(p, nivel):
        try:
            with os.scandir(p) as it:
                for e in it:
                    if e.is_dir(follow_symlinks=False):
                        if nivel < profundidade and e.name.lower() not in PULAR_PASTAS and not e.name.startswith("."):
                            andar(e.path, nivel + 1)
                    elif os.path.splitext(e.name)[1].lower() in MIDIA:
                        t = e.stat().st_mtime
                        if t >= desde:
                            achados.append((t, e.path))
        except OSError:
            pass
    if pasta and os.path.isdir(pasta):
        andar(pasta, 0)
    return sorted(achados)


class Coletor:
    def __init__(self, raiz=RAIZ, sessoes=SESSOES, dados=DADOS):
        self.raiz, self.sessoes_dir, self.dados = Path(raiz), Path(sessoes), Path(dados)
        self.raiz_txt = str(self.raiz).lower()
        self.trava = threading.Lock()
        self.mudou = threading.Condition(self.trava)
        self.versao = 0
        self.estado = {}
        self.coletado_em = 0
        self.vistos = set()
        self.trabalhos = {}       # id -> trabalho
        self.membro_de = {}       # pid -> id do trabalho
        self.sessoes = {}         # pid -> sessão
        self.acoes = {}           # agente -> {"texto", "quando"}
        self.offsets = {}         # arquivo jsonl -> posição
        self.arquivos = {}        # id -> caminho (só mídias que o coletor achou)
        self.videos_vistos = {}
        self.gpu = None
        self.dados.mkdir(parents=True, exist_ok=True)
        self.historico = self._ler_historico()
        self.ultimo_lento = 0
        self.ultimo_pid_scan = {}

    # ---------- histórico persistente ----------
    def _ler_historico(self):
        try:
            itens = json.loads((self.dados / "historico.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []
        for i in itens:
            p = i.pop("_preview_path", None)
            if p and self._permitido(p):
                i["preview"] = self._registrar(p)
        return itens if isinstance(itens, list) else []

    def _gravar_historico(self):
        saida = []
        caminho_de = {v: k for k, v in self.arquivos.items()}
        for i in self.historico[:HISTORICO]:
            j = dict(i)
            if j.get("preview"):
                j["_preview_path"] = self.arquivos.get(j["preview"])
            saida.append(j)
        tmp = self.dados / "historico.json.tmp"
        tmp.write_text(json.dumps(saida, ensure_ascii=False), encoding="utf-8")
        for _ in range(20):
            try:
                os.replace(tmp, self.dados / "historico.json")
                return
            except PermissionError:
                time.sleep(0.05)

    def _registrar(self, caminho):
        i = hashlib.sha1(str(caminho).encode("utf-8")).hexdigest()[:16]
        self.arquivos[i] = str(caminho)
        return i

    def _permitido(self, caminho):
        p = str(caminho).lower()
        return p.startswith(self.raiz_txt) and os.path.splitext(p)[1] in IMAGEM and not SENSIVEL.search(os.path.basename(p))

    def caminho_arquivo(self, i):
        p = self.arquivos.get(i)
        return p if p and self._permitido(p) and os.path.isfile(p) else None

    # ---------- agentes ----------
    def agentes_conhecidos(self):
        nomes = set()
        try:
            for e in os.scandir(self.raiz):
                m = re.fullmatch(r"([a-z0-9_]+)-[0-9a-f]{8}", e.name, re.I)
                if e.is_dir() and m:
                    nomes.add(m[1].lower())
        except OSError:
            pass
        return nomes

    def dono(self, texto):
        m = PASTA_AGENTE.search(texto or "")
        return m[1].lower() if m else ""

    # ---------- processos ----------
    def _info(self, pid):
        try:
            p = psutil.Process(pid)
            with p.oneshot():
                nome = p.name()
                if nome.lower() in IGNORAR and nome.lower() != "claude.exe":
                    return None
                try:
                    cwd = p.cwd()
                except (psutil.Error, OSError):
                    cwd = ""
                try:
                    cmd = p.cmdline()
                except (psutil.Error, OSError):
                    cmd = []
                return {"pid": pid, "ppid": p.ppid(), "nome": nome, "cwd": cwd, "cmd": " ".join(cmd),
                        "inicio": p.create_time()}
        except (psutil.Error, OSError):
            return None

    def _toca_raiz(self, info):
        return info["cwd"].lower().startswith(self.raiz_txt) or self.raiz_txt in info["cmd"].lower()

    def _dono_por_ancestral(self, pid):
        try:
            for anc in psutil.Process(pid).parents()[:8]:
                try:
                    d = self.dono(anc.cwd()) or self.dono(" ".join(anc.cmdline()))
                except (psutil.Error, OSError):
                    continue
                if d:
                    return d
        except (psutil.Error, OSError):
            pass
        return ""

    def _scripts(self, info):
        """(scripts da linha de comando, scripts só citados dentro de um comando do agente)."""
        achados = [s for s in SCRIPT.findall(info["cmd"]) if s.lower() not in ("python.exe",)]
        reais, citados = [], []
        for s in achados:
            if RUN_FILE.match(s):
                # comando do agente: pega só os nomes de script citados dentro dele
                caminho = os.path.join(info["cwd"], ".agentes", s)
                try:
                    with open(caminho, encoding="utf-8", errors="replace") as fh:
                        conteudo = fh.read(6000)
                    dentro = [x for x in SCRIPT.findall(conteudo) if not RUN_FILE.match(x)]
                    citados += [x for x in dentro if limpar(x)]
                    for ferramenta in ("ffmpeg", "sd-cli"):
                        if ferramenta in conteudo.lower():
                            citados.append(ferramenta)
                except OSError:
                    pass
            elif limpar(s):
                reais.append(s)
        return reais, citados

    def _descrever(self, trabalho):
        scripts, exes, citados = [], [], []
        for info in trabalho["membros"].values():
            r, ci = self._scripts(info)
            scripts += r
            citados += ci
            if info["nome"].lower() not in INVOLUCRO and not info["nome"].lower().startswith("python"):
                exes.append(info["nome"].rsplit(".", 1)[0])
        scripts = [s for s in scripts if s.lower() not in SCRIPTS_IGNORADOS]
        principal = scripts[-1] if scripts else (exes[-1] if exes else "")
        acao = self.acoes.get(trabalho["agente"])
        acao_txt = acao["texto"] if acao and acao["quando"] >= trabalho["inicio"] - 30 else ""
        funcao = funcao_de(principal, *scripts, *exes) or funcao_de(*citados) or funcao_de(acao_txt)
        if principal:
            rotulo = principal
        elif trabalho["comando_agente"]:
            rotulo = "Comando do agente" + (f" ({', '.join(dict.fromkeys(citados))[:80]})" if citados else "")
        elif acao_txt and (trabalho["via_sessao"] or trabalho["raiz_nome"].lower() in INVOLUCRO):
            rotulo = acao_txt
        else:
            rotulo = trabalho["raiz_nome"]
        trabalho.update(rotulo=rotulo, funcao=funcao or ("Rodando " + rotulo if principal else "Rodando comando"),
                        generico=not principal)

    def _novo_trabalho(self, info, agente):
        tid = f"p{info['pid']}-{int(info['inicio'])}"
        script_dir = ""
        for s in SCRIPT.findall(info["cmd"]):
            if not RUN_FILE.match(s):
                cand = os.path.join(info["cwd"], s) if not os.path.isabs(s) else s
                if os.path.isfile(cand):
                    script_dir = os.path.dirname(os.path.abspath(cand))
        try:
            pai = psutil.Process(info["ppid"]).name().lower()
        except (psutil.Error, OSError):
            pai = ""
        t = {"id": tid, "agente": agente or "?", "pid": info["pid"], "inicio": info["inicio"],
             "handle": abrir_handle(info["pid"]), "membros": {info["pid"]: info}, "raiz_nome": info["nome"],
             "pasta": script_dir or info["cwd"], "via_sessao": pai == "claude.exe",
             "comando_agente": any(RUN_FILE.match(s) for s in SCRIPT.findall(info["cmd"])),
             "log": None, "linhas": [], "pct": None, "novos": 0, "ultimo_arquivo": "", "preview": None,
             "proximo_scan": 0}
        self.trabalhos[tid] = t
        self.membro_de[info["pid"]] = tid
        return t

    def _ver_processos(self):
        pids = set(psutil.pids())
        novos = sorted(pids - self.vistos)
        self.vistos = pids
        infos = [i for i in (self._info(p) for p in novos) if i]
        for info in sorted(infos, key=lambda i: i["inicio"]):
            nome = info["nome"].lower()
            if nome == "claude.exe":
                ag = self.dono(info["cwd"])
                if ag:
                    modelo = re.search(r"--model\s+([\w.\-]+)", info["cmd"])
                    self.sessoes[info["pid"]] = {"agente": ag, "inicio": info["inicio"], "pid": info["pid"],
                                                 "modelo": modelo[1] if modelo else ""}
                continue
            if any(s.lower() in SCRIPTS_IGNORADOS for s in SCRIPT.findall(info["cmd"])):
                continue
            pai = self.membro_de.get(info["ppid"])
            proprios = {s.lower() for s in SCRIPT.findall(info["cmd"]) if not RUN_FILE.match(s)}
            if pai in self.trabalhos and proprios:
                ja = {s.lower() for i in self.trabalhos[pai]["membros"].values()
                      for s in SCRIPT.findall(i["cmd"]) if not RUN_FILE.match(s)}
                if not proprios <= ja:
                    # script diferente lançado por um comando: vira trabalho próprio, do mesmo agente
                    t = self._novo_trabalho(info, self.trabalhos[pai]["agente"])
                    self._descrever(t)
                    continue
            if pai in self.trabalhos:
                t = self.trabalhos[pai]
                t["membros"][info["pid"]] = info
                self.membro_de[info["pid"]] = pai
                novo_dir = [s for s in SCRIPT.findall(info["cmd"]) if not RUN_FILE.match(s)]
                if novo_dir:
                    cand = os.path.join(info["cwd"], novo_dir[-1])
                    if os.path.isfile(cand):
                        t["pasta"] = os.path.dirname(os.path.abspath(cand))
                self._descrever(t)
                continue
            if not self._toca_raiz(info):
                continue
            agente = self.dono(info["cwd"]) or self.dono(info["cmd"]) or self._dono_por_ancestral(info["pid"])
            t = self._novo_trabalho(info, agente)
            self._descrever(t)

        agora = time.time()
        for sid, s in list(self.sessoes.items()):
            if sid not in pids:
                del self.sessoes[sid]
                dur = agora - s["inicio"]
                if dur >= SESSAO_REGISTRA:
                    acao = self.acoes.get(s["agente"])
                    self._arquivar({"id": f"s{sid}-{int(s['inicio'])}", "agente": s["agente"], "tipo": "sessao",
                                    "rotulo": "Sessão de trabalho encerrada", "funcao": "Conversa/tarefa do agente",
                                    "inicio": s["inicio"], "fim": agora, "codigo": None, "ok": True,
                                    "ultimaLinha": acao["texto"] if acao else "", "novos": 0, "preview": None})

        for tid, t in list(self.trabalhos.items()):
            vivos = {p: i for p, i in t["membros"].items() if p in pids and self._mesmo(p, i)}
            codigo = codigo_saida(t["handle"])
            raiz_viva = codigo is None and t["pid"] in vivos
            if raiz_viva or vivos:
                if t["generico"] and agora - t["inicio"] < 20:
                    self._descrever(t)
                continue
            self._finalizar(t, codigo, agora)

    def _mesmo(self, pid, info):
        try:
            return abs(psutil.Process(pid).create_time() - info["inicio"]) < 1
        except (psutil.Error, OSError):
            return False

    def _finalizar(self, t, codigo, agora):
        del self.trabalhos[t["id"]]
        for p in t["membros"]:
            self.membro_de.pop(p, None)
        fechar_handle(t["handle"])
        dur = agora - t["inicio"]
        self._ler_log(t, final=True)
        erro_log = tem_erro(t["linhas"][-6:])
        ok = (codigo in (0, None)) and not erro_log
        if dur < REGISTRAR_APOS:
            return
        motivo = ""
        if not ok:
            motivo = f"saiu com código {codigo}" if codigo not in (0, None) else "o log terminou com erro"
        self._arquivar({"id": t["id"], "agente": t["agente"], "tipo": "programa", "rotulo": t["rotulo"],
                        "funcao": t["funcao"], "inicio": t["inicio"], "fim": agora, "codigo": codigo, "ok": ok,
                        "motivo": motivo, "ultimaLinha": (t["linhas"] or [""])[-1],
                        "log": os.path.basename(t["log"]) if t["log"] else "", "novos": t["novos"],
                        "ultimoArquivo": t["ultimo_arquivo"], "preview": t["preview"]})

    def _arquivar(self, item):
        item["duracao"] = round(item["fim"] - item["inicio"])
        self.historico.insert(0, item)
        del self.historico[HISTORICO:]
        self._gravar_historico()

    # ---------- logs e arquivos de cada trabalho ----------
    def _achar_log(self, t):
        for info in t["membros"].values():
            for alvo in REDIRECIONA.findall(info["cmd"]):
                cand = alvo if os.path.isabs(alvo) else os.path.join(info["cwd"], alvo)
                if os.path.isfile(cand) and not SENSIVEL.search(os.path.basename(cand)):
                    return cand
        # o arquivo que o próprio processo tem aberto (stdout redirecionado ou log aberto pelo script)
        for pid in list(t["membros"]):
            try:
                abertos = [f.path for f in psutil.Process(pid).open_files()]
            except (psutil.Error, OSError):
                continue
            for f in abertos:
                if f.lower().endswith((".log", ".txt")) and not SENSIVEL.search(os.path.basename(f)):
                    return f
        if time.time() - t["inicio"] < 4:
            return None  # dá tempo de o processo abrir o próprio log antes de adivinhar pela pasta
        pastas = [t["pasta"], os.path.join(t["pasta"], "logs")]
        cands = []
        for pasta in pastas:
            try:
                for e in os.scandir(pasta):
                    if e.is_file() and e.name.lower().endswith(".log") and not SENSIVEL.search(e.name):
                        if e.stat().st_mtime >= t["inicio"] - 2:
                            cands.append((e.stat().st_mtime, e.path))
            except OSError:
                pass
        return max(cands)[1] if cands else None

    def _ler_log(self, t, final=False):
        if not t["log"] and (final or time.time() >= t.get("proximo_log", 0)):
            t["proximo_log"] = time.time() + 2
            t["log"] = self._achar_log(t)
        if t["log"]:
            t["linhas"] = ultimas_linhas(t["log"], 8)
            t["pct"] = progresso(t["linhas"][-3:])

    def _ver_arquivos(self, t, agora):
        if agora < t["proximo_scan"]:
            return
        t["proximo_scan"] = agora + 3
        pastas = {t["pasta"]}
        if t["log"]:
            pastas.add(os.path.dirname(t["log"]))
        achados = []
        for p in pastas:
            if p and os.path.normcase(p) != os.path.normcase(str(self.raiz)):
                achados += varrer_midias(p, t["inicio"])
        achados = [a for a in achados if agora - a[0] > 1.5]  # recém-criado pode estar pela metade
        if achados:
            achados.sort()
            t["novos"] = len(achados)
            t["ultimo_arquivo"] = os.path.basename(achados[-1][1])
            imgs = [p for _, p in achados if os.path.splitext(p)[1].lower() in IMAGEM]
            if imgs and self._permitido(imgs[-1]):
                t["preview"] = self._registrar(imgs[-1])

    # ---------- log das sessões (o que o agente está fazendo) ----------
    def _ver_sessoes_jsonl(self):
        try:
            pastas = [e for e in os.scandir(self.sessoes_dir) if e.is_dir()]
        except OSError:
            return
        agora = time.time()
        for pasta in pastas:
            m = PASTA_SESSAO.search(pasta.name)
            if not m:
                continue
            agente = m[1].lower()
            try:
                arquivos = [e for e in os.scandir(pasta.path) if e.name.endswith(".jsonl")]
            except OSError:
                continue
            for e in arquivos:
                try:
                    st = e.stat()
                except OSError:
                    continue
                if agora - st.st_mtime > 6 * 3600 and e.path not in self.offsets:
                    continue
                pos = self.offsets.get(e.path)
                if pos is None:
                    pos = max(0, st.st_size - 400_000)
                if st.st_size < pos:
                    pos = 0
                if st.st_size == pos:
                    self.offsets[e.path] = pos
                    continue
                try:
                    with open(e.path, "rb") as fh:
                        fh.seek(pos)
                        bloco = fh.read(min(st.st_size - pos, 4_000_000))
                except OSError:
                    continue
                fim = bloco.rfind(b"\n")
                if fim < 0:
                    continue
                self.offsets[e.path] = pos + fim + 1
                for linha in bloco[:fim].splitlines():
                    self._linha_sessao(agente, linha)

    def _linha_sessao(self, agente, linha):
        if b'"assistant"' not in linha:
            return
        try:
            o = json.loads(linha)
        except ValueError:
            return
        if o.get("type") != "assistant" or o.get("isSidechain"):
            return
        quando = quando_iso(o.get("timestamp"))
        conteudo = (o.get("message") or {}).get("content")
        if not quando or not isinstance(conteudo, list):
            return
        texto = ""
        for c in conteudo:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                texto = acao_de_ferramenta(str(c.get("name", "")), c.get("input"))
            elif c.get("type") == "text" and not texto:
                texto = "Escrevendo a resposta"
            elif c.get("type") == "thinking" and not texto:
                texto = "Pensando"
        atual = self.acoes.get(agente)
        if texto and (not atual or quando >= atual["quando"]):
            self.acoes[agente] = {"texto": texto, "quando": quando}

    # ---------- vídeos prontos na pasta compartilhada ----------
    def _ver_videos(self, agora):
        pasta = self.raiz / "shared" / "video"
        primeira = not self.videos_vistos
        for t, p in varrer_midias(str(pasta), agora - 7 * 86400 if primeira else agora - 3600, profundidade=2):
            if not p.lower().endswith(".mp4"):
                continue
            tam = os.path.getsize(p) if os.path.exists(p) else 0
            antigo = self.videos_vistos.get(p)
            if primeira or (antigo and antigo.get("feito")):
                self.videos_vistos[p] = {"tam": tam, "desde": t, "feito": True}
                continue
            if not antigo or antigo["tam"] != tam:
                self.videos_vistos[p] = {"tam": tam, "desde": agora, "feito": False}
            elif agora - antigo["desde"] >= 5 and tam > 0:
                antigo["feito"] = True
                rel = os.path.relpath(p, pasta)
                self._arquivar({"id": "v" + hashlib.sha1(p.encode()).hexdigest()[:12], "agente": "",
                                "tipo": "arquivo", "rotulo": rel.replace("\\", "/"), "funcao": "Vídeo salvo",
                                "inicio": t, "fim": agora, "codigo": None, "ok": True,
                                "ultimaLinha": f"{tam / 1e6:.1f} MB em shared/video", "novos": 1, "preview": None})
        if primeira and not self.videos_vistos:
            self.videos_vistos["_"] = {"feito": True, "tam": 0, "desde": 0}

    # ---------- status antigo (quando o agente registra) ----------
    def _recados(self, agora):
        saida = {}
        for arq in (self.raiz / "shared" / "status").glob("agente-*.json"):
            try:
                d = json.loads(arq.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError):
                continue
            if isinstance(d, dict) and d.get("trabalhando") and agora - d.get("atualizado", 0) < 30 * 60:
                saida[arq.stem.removeprefix("agente-")] = {
                    "texto": limpar(d.get("texto")), "etapa": limpar(d.get("etapa"), 40), "quando": d.get("atualizado")}
        return saida

    def _ver_gpu(self):
        while True:
            try:
                r = subprocess.run(["nvidia-smi", "--format=csv,noheader,nounits",
                                    "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu"],
                                   capture_output=True, text=True, timeout=8,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                uso, usada, total, temp = [int(x) for x in r.stdout.splitlines()[0].split(",")]
                self.gpu = {"uso": uso, "mem": usada, "total": total, "temp": temp}
            except Exception:
                self.gpu = None
            time.sleep(5)

    # ---------- montagem do estado ----------
    def _montar(self, agora):
        recados = self._recados(agora)
        cards = {}
        def card(ag):
            return cards.setdefault(ag, {"agente": ag, "desde": agora, "sessao": None, "acao": None,
                                         "trabalhos": [], "recado": recados.get(ag)})
        for s in self.sessoes.values():
            c = card(s["agente"])
            c["sessao"] = {"desde": s["inicio"], "modelo": s["modelo"]}
            c["desde"] = min(c["desde"], s["inicio"])
        for t in self.trabalhos.values():
            if agora - t["inicio"] < MOSTRAR_APOS:
                continue
            c = card(t["agente"])
            c["desde"] = min(c["desde"], t["inicio"])
            c["trabalhos"].append({"id": t["id"], "rotulo": t["rotulo"], "funcao": t["funcao"], "desde": t["inicio"],
                                   "pct": t["pct"], "ultimaLinha": (t["linhas"] or [""])[-1],
                                   "log": os.path.basename(t["log"]) if t["log"] else "", "novos": t["novos"],
                                   "ultimoArquivo": t["ultimo_arquivo"], "preview": t["preview"]})
        for ag, c in cards.items():
            a = self.acoes.get(ag)
            if a and agora - a["quando"] < 3600:
                c["acao"] = a
            c["trabalhos"].sort(key=lambda x: x["desde"])
        todos = self.agentes_conhecidos() | set(self.acoes)
        parados = []
        for ag in sorted(todos - set(cards)):
            ultimo = max([self.acoes.get(ag, {}).get("quando", 0)] +
                         [h["fim"] for h in self.historico if h.get("agente") == ag][:1])
            parados.append({"agente": ag, "ultimo": ultimo or None,
                            "acao": (self.acoes.get(ag) or {}).get("texto", "")})
        parados.sort(key=lambda x: -(x["ultimo"] or 0))
        return {"agora": sorted(cards.values(), key=lambda c: c["desde"]), "parados": parados,
                "terminou": [h for h in self.historico if h.get("ok")][:40],
                "erros": [h for h in self.historico if not h.get("ok")][:40], "gpu": self.gpu}

    def passo(self):
        agora = time.time()
        self._ver_sessoes_jsonl()
        self._ver_processos()
        for t in list(self.trabalhos.values()):
            if agora - t["inicio"] >= 1:
                self._ler_log(t)
                self._ver_arquivos(t, agora)
        if agora - self.ultimo_lento >= 3:
            self.ultimo_lento = agora
            self._ver_videos(agora)
        novo = self._montar(agora)
        with self.mudou:
            self.coletado_em = time.time()
            if json.dumps(novo, sort_keys=True, default=str) != json.dumps(self.estado, sort_keys=True, default=str):
                self.estado = novo
                self.versao += 1
            self.mudou.notify_all()

    def rodar(self, intervalo=1.0):
        threading.Thread(target=self._ver_gpu, daemon=True).start()
        while True:
            inicio = time.time()
            try:
                self.passo()
            except Exception as e:  # o coletor nunca pode morrer por um arquivo estranho
                with open(self.dados / "erros-coletor.log", "a", encoding="utf-8") as fh:
                    fh.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {type(e).__name__}: {e}\n")
            time.sleep(max(0.2, intervalo - (time.time() - inicio)))
