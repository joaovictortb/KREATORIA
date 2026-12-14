"""Orquestra a produção de uma parte, etapa por etapa, cada uma em processo próprio.

    python -m estudio produzir <serie> <parte> [--formatos v,h] [--ate etapa] [--sem-revisao]
    python -m estudio aprovar <serie> <parte>          # libera as imagens depois de ver a folha de revisão

Etapas: imagens -> revisão das imagens (pausa) -> animação -> narração -> montagem -> conferência do vídeo.
Tudo é retomável: rodar de novo pula o que já está pronto. Estado em pN/estado.json (o painel lê).
"""
import argparse, json, os, subprocess, sys, time

from . import qualidade
from .serie import Serie

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ETAPAS = ["imagens", "revisao", "nitidez", "animacao", "narracao", "montagem", "conferencia"]
NOMES_FMT = {"v": "vertical", "h": "horizontal"}
TAM_FMT = {"v": (1080, 1920), "h": (1920, 1080)}


class Producao:
    def __init__(self, serie, parte, formatos):
        self.s = Serie.abrir(serie); self.n = parte; self.fmts = formatos
        self.P = self.s.parte(parte)
        self.arq_estado = os.path.join(self.P, "estado.json")
        self.estado = json.load(open(self.arq_estado, encoding="utf-8")) if os.path.exists(self.arq_estado) else {}
        self.log = open(os.path.join(self.P, "producao.log"), "a", encoding="utf-8")

    def marcar(self, etapa, situacao, detalhe=""):
        self.estado[etapa] = {"situacao": situacao, "quando": time.strftime("%Y-%m-%d %H:%M:%S"), "detalhe": detalhe}
        json.dump(self.estado, open(self.arq_estado, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        self.escrever(f"== {etapa}: {situacao} {detalhe}")

    def escrever(self, txt):
        print(txt, flush=True); self.log.write(txt + "\n"); self.log.flush()

    def processo(self, modulo, *args):
        """Etapa pesada em processo próprio: quando ele termina, toda a memória (RAM e placa) volta."""
        env = {k: v.strip('"') for k, v in os.environ.items()}
        env.update(PYTHONIOENCODING="utf-8", HF_HOME=r"D:\caches\hf", HF_HUB_CACHE=r"D:\caches\hf\hub",
                   HUGGINGFACE_HUB_CACHE=r"D:\caches\hf\hub", TRANSFORMERS_CACHE=r"D:\caches\hf\transformers",
                   TORCH_HOME=r"D:\caches\torch")
        cmd = [sys.executable, "-m", f"estudio.{modulo}", self.s.pasta, str(self.n), *args]
        p = subprocess.Popen(cmd, cwd=AQUI, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for linha in p.stdout:
            self.log.write(linha); self.log.flush()
            if not linha.startswith(("Loading", "  0%", "Fetching")):
                print(linha, end="", flush=True)
        if p.wait() != 0:
            raise RuntimeError(f"etapa {modulo} falhou (código {p.returncode}); detalhes em {self.P}\\producao.log")

    def rodar(self, ate=None, sem_revisao=False):
        fmts_curto = ",".join(self.fmts)
        for etapa in ETAPAS:
            self.marcar(etapa, "rodando")
            try:
                if etapa == "imagens":
                    self.processo("imagens", "--formatos", fmts_curto)
                elif etapa == "revisao":
                    folha = qualidade.folha_revisao(self.s, self.n, self.fmts[0])
                    aprovado = os.path.join(self.P, "imagens_aprovadas.txt")
                    if not sem_revisao and not os.path.exists(aprovado):
                        self.marcar(etapa, "esperando", f"ver {folha} e rodar: python -m estudio aprovar {self.s.slug} {self.n}")
                        return False
                elif etapa == "nitidez":
                    if self.s.nitidez:
                        self.processo("imagens", "--formatos", fmts_curto, "--refinar")
                elif etapa == "animacao":
                    self.processo("animacao", "--formatos", fmts_curto)
                elif etapa == "narracao":
                    self.processo("narracao")
                elif etapa == "montagem":
                    modulo = "render_jose" if self.s.formato == "jose" else "montagem"
                    self.processo(modulo, "--formatos", ",".join(NOMES_FMT[f] for f in self.fmts))
                elif etapa == "conferencia":
                    for f in self.fmts:
                        arq = os.path.join(self.P, f"{self.s.slug}_parte{self.n}_{NOMES_FMT[f]}.mp4")
                        problemas = qualidade.conferir_video(arq, *TAM_FMT[f])
                        if problemas:
                            raise RuntimeError(f"vídeo {NOMES_FMT[f]} reprovado: " + "; ".join(problemas))
                self.marcar(etapa, "feito")
            except Exception as e:
                self.marcar(etapa, "erro", str(e)); raise
            if etapa == ate:
                return True
        return True


def main():
    ap = argparse.ArgumentParser(prog="python -m estudio")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("produzir"); p.add_argument("serie"); p.add_argument("parte", type=int)
    p.add_argument("--formatos", default="v,h"); p.add_argument("--ate", choices=ETAPAS); p.add_argument("--sem-revisao", action="store_true")
    q = sub.add_parser("aprovar"); q.add_argument("serie"); q.add_argument("parte", type=int)
    q.add_argument("--escolha", default="", help="candidato por cena, ex.: 1=2,3=1 (as outras ficam no c1)")
    a = ap.parse_args()
    # a saída das etapas traz barras de progresso em Unicode; o console/arquivo do Windows é cp1252
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8", errors="replace")
    if a.cmd == "aprovar":
        from .imagens import escolher
        s = Serie.abrir(a.serie)
        escolhas = {int(x.split("=")[0]): int(x.split("=")[1]) for x in a.escolha.split(",") if x}
        if escolhas:
            escolher(s, a.parte, escolhas)
        open(os.path.join(s.parte(a.parte), "imagens_aprovadas.txt"), "w").write(time.strftime("%Y-%m-%d %H:%M:%S") + f" {escolhas}")
        print("imagens aprovadas"); return
    Producao(a.serie, a.parte, a.formatos.split(",")).rodar(a.ate, a.sem_revisao)


if __name__ == "__main__":
    main()
