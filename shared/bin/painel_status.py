"""Registro de status dos agentes, lido pelo painel ao vivo (painel_agentes.py).

Uso (cada agente escreve só o próprio status):
  python painel_status.py agora     AGENTE ATIVIDADE "o que estou fazendo" [--etapa "3 de 12"] [--projeto salmo91]
  python painel_status.py fim       AGENTE "resultado" [--erro]
  python painel_status.py tarefa    NUMERO ESTADO "título" [--nota "..."]
  python painel_status.py publicado "título" REDE [--link https://...]
ATIVIDADE: imagens, video, voz, edicao, publicando, revisando, outro
ESTADO: todo, in_progress, in_review, done, canceled
"""
import argparse, json, os, re, time
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "status"
ATIVIDADES = ("imagens", "video", "voz", "edicao", "publicando", "revisando", "outro")
ESTADOS = ("todo", "in_progress", "in_review", "done", "canceled")


def ler(arquivo, padrao):
    """JSON do arquivo; o padrão se faltar, estiver quebrado ou for de outro tipo."""
    try: dados = json.loads(arquivo.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError): return padrao
    return dados if isinstance(dados, type(padrao)) else padrao


def gravar(arquivo, dados):
    """Troca o arquivo de uma vez, para o painel nunca ler pela metade."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    tmp = arquivo.with_name(f"{arquivo.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    for tentativa in range(20):
        try: return os.replace(tmp, arquivo)
        except PermissionError:  # Windows: o painel está lendo neste instante
            if tentativa == 19: raise
            time.sleep(0.05)


def nome_agente(texto):
    nome = texto.lstrip("@").lower()
    if not re.fullmatch(r"[a-z0-9_-]{1,32}", nome):
        raise ValueError(f"nome de agente inválido: {texto!r}")
    return nome


def arquivo_do(agente, pasta):
    return pasta / f"agente-{nome_agente(agente)}.json"


def agora(agente, atividade, texto, etapa="", projeto="", pasta=PASTA):
    if atividade not in ATIVIDADES:
        raise ValueError(f"atividade deve ser uma de: {', '.join(ATIVIDADES)}")
    arq, t = arquivo_do(agente, pasta), time.time()
    d = ler(arq, {})
    mesma = d.get("trabalhando") and d.get("atividade") == atividade and d.get("projeto") == projeto
    d.update(agente=nome_agente(agente), trabalhando=True, atividade=atividade, texto=texto,
             etapa=etapa, projeto=projeto, desde=d["desde"] if mesma else t, atualizado=t)
    gravar(arq, d)


def fim(agente, resultado, erro=False, pasta=PASTA):
    arq, t = arquivo_do(agente, pasta), time.time()
    d = ler(arq, {})
    d.update(agente=nome_agente(agente), trabalhando=False, atualizado=t,
             resultado={"texto": resultado, "ok": not erro, "quando": t})
    gravar(arq, d)


def tarefa(numero, estado, titulo, nota="", pasta=PASTA):
    if estado not in ESTADOS:
        raise ValueError(f"estado deve ser um de: {', '.join(ESTADOS)}")
    arq = pasta / "tarefas.json"
    todas = ler(arq, {})
    todas[str(int(numero))] = {"estado": estado, "titulo": titulo, "nota": nota, "atualizado": time.time()}
    gravar(arq, todas)


def publicado(titulo, rede, link="", pasta=PASTA):
    if link and not link.startswith("https://"):
        raise ValueError("o link precisa começar com https://")
    arq = pasta / "publicados.json"
    gravar(arq, ler(arq, []) + [{"titulo": titulo, "rede": rede, "link": link, "quando": time.time()}])


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for nome, posicionais, opcoes in (
            ("agora", ("agente", "atividade", "texto"), ("etapa", "projeto")),
            ("fim", ("agente", "resultado"), ()),
            ("tarefa", ("numero", "estado", "titulo"), ("nota",)),
            ("publicado", ("titulo", "rede"), ("link",))):
        s = sub.add_parser(nome)
        for a in posicionais: s.add_argument(a)
        for o in opcoes: s.add_argument(f"--{o}", default="")
        if nome == "fim": s.add_argument("--erro", action="store_true")
    args = vars(p.parse_args(argv))
    acao = {"agora": agora, "fim": fim, "tarefa": tarefa, "publicado": publicado}[args.pop("cmd")]
    try: acao(**args)
    except ValueError as e: p.error(str(e))


if __name__ == "__main__":
    main()
