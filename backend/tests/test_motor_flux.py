import sys
import time
from pathlib import Path

from app.motor_flux import MotorFlux, ProcessoResidente
from app.motor_voz import ContextoGeracao

# Residente de mentira: fala o mesmo protocolo JSON por linha e grava um PNG fake em "saida".
STUB = r"""
import json, sys, os
for linha in sys.stdin:
    p = json.loads(linha)
    if "FALHA" in p["prompt"]:
        print(json.dumps({"ok": False, "erro": "RuntimeError: sem memória"}), flush=True); continue
    if "MORRE" in p["prompt"]:
        sys.exit(1)
    os.makedirs(os.path.dirname(p["saida"]), exist_ok=True)
    open(p["saida"], "wb").write(b"\x89PNG-stub:" + p["prompt"].encode())
    print(json.dumps({"ok": True, "saida": p["saida"], "segundos": 0.1}), flush=True)
"""


class Gravacao:
    def __init__(self, cancelar=False):
        self.progressos = []
        self.concluido = None
        self._cancelar = cancelar

    def progresso(self, pct):
        self.progressos.append(pct)

    def concluir(self, erro, arquivos):
        self.concluido = (erro, arquivos)

    def cancelado(self):
        return self._cancelar


def contexto(tmp_path: Path, prompts, grav: Gravacao) -> ContextoGeracao:
    return ContextoGeracao(
        textos=prompts,
        narrador_id=None,
        pasta_saida=tmp_path / "imagens",
        progresso=grav.progresso,
        concluir=grav.concluir,
        cancelado=grav.cancelado,
    )


def residente_stub(tmp_path: Path) -> ProcessoResidente:
    script = tmp_path / "stub.py"
    script.write_text(STUB, encoding="utf-8")
    return ProcessoResidente(comando=[sys.executable, str(script)], cwd=tmp_path)


def test_gera_uma_imagem_por_cena_pelo_processo_residente(tmp_path):
    residente = residente_stub(tmp_path)
    grav = Gravacao()
    try:
        MotorFlux(residente).executar(contexto(tmp_path, ["Abraão", "estrelas"], grav))
    finally:
        residente.encerrar()

    assert grav.concluido[0] is None
    assert [Path(a).name for a in grav.concluido[1]] == ["cena01.png", "cena02.png"]
    assert (tmp_path / "imagens" / "cena02.png").read_bytes() == b"\x89PNG-stub:estrelas"
    assert grav.progressos == [0.0, 50.0]


def test_resposta_de_erro_do_residente_vira_erro_da_geracao(tmp_path):
    residente = residente_stub(tmp_path)
    grav = Gravacao()
    try:
        MotorFlux(residente).executar(contexto(tmp_path, ["ok", "FALHA aqui"], grav))
    finally:
        residente.encerrar()
    assert grav.concluido == ("RuntimeError: sem memória", [str(tmp_path / "imagens" / "cena01.png")])


def test_processo_que_morre_no_pedido_vira_erro(tmp_path):
    residente = residente_stub(tmp_path)
    grav = Gravacao()
    try:
        MotorFlux(residente).executar(contexto(tmp_path, ["MORRE"], grav))
    finally:
        residente.encerrar()
    assert grav.concluido[0] == "processo residente encerrou durante o pedido"


def test_sem_prompt_vira_erro(tmp_path):
    grav = Gravacao()
    MotorFlux(residente_stub(tmp_path)).executar(contexto(tmp_path, [], grav))
    assert grav.concluido == ("Nenhuma cena com prompt de imagem", [])


def test_cancelamento_para_antes_de_pedir(tmp_path):
    chamadas = []

    class Falso:
        def pedir(self, pedido):
            chamadas.append(pedido)
            return {"ok": True}

    grav = Gravacao(cancelar=True)
    MotorFlux(Falso()).executar(contexto(tmp_path, ["a"], grav))
    assert chamadas == [] and grav.concluido is None


def test_processo_e_reiniciado_depois_de_morrer(tmp_path):
    residente = residente_stub(tmp_path)
    try:
        grav = Gravacao()
        MotorFlux(residente).executar(contexto(tmp_path, ["MORRE"], grav))
        grav2 = Gravacao()
        MotorFlux(residente).executar(contexto(tmp_path, ["depois"], grav2))
        assert grav2.concluido[0] is None
    finally:
        residente.encerrar()


def test_iniciar_roda_em_thread(tmp_path):
    residente = residente_stub(tmp_path)
    grav = Gravacao()
    try:
        MotorFlux(residente).iniciar(contexto(tmp_path, ["a"], grav))
        for _ in range(200):
            if grav.concluido is not None:
                break
            time.sleep(0.02)
    finally:
        residente.encerrar()
    assert grav.concluido[0] is None
