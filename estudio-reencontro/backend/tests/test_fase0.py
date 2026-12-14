"""Regressões da Fase 0: fluxo destravado, sem gerações duplicadas, reinício, SSE e trava da placa."""

import sys
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.armazenamento import Armazenamento
from app.contexto import ContextoGeracao, pulsando
from app.dominio import (
    HEARTBEAT_MORTO_S,
    MOTOR_DA_ETAPA,
    Cena,
    EtapaRegistro,
    Geracao,
    GeracaoStatus,
)
from app.eventos import Barramento
from app.main import _fluxo_sse, criar_app
from app.motor_demo import RECEITAS, MotorDemo
from app.motor_flux import MotorFlux, ProcessoResidente
from app.motor_voz import MotorVoxCPM2
from app.servico import EstudioServico
from app.trava_gpu import TravaGpu

VID = "jonas/p1"


class MotorGuarda:
    """Guarda os contextos recebidos; o teste decide quando o motor avança."""

    nome = "teste"

    def __init__(self):
        self.contextos = []

    def iniciar(self, contexto):
        self.contextos.append(contexto)


class Relogio:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def estudio(tmp_path):
    relogio = Relogio()

    def montar(motores=None):
        servico = EstudioServico(
            Armazenamento(tmp_path / "estudio.json"),
            Barramento(),
            motores=motores,
            relogio=relogio,
            gpu=lambda: None,
            voice_studio=lambda: False,
            pasta_audio=tmp_path / "audio",
        )
        return servico, relogio

    return montar


def video_na_narracao(servico):
    servico.criar_video(serie="jonas", parte=1, titulo="Jonas", formatos=["9:16"])
    video = servico.store.videos[VID]
    video.blocos = ["um", "dois"]
    for etapa in ["ideia", "roteiro", "cenas", "personagens", "imagens", "animacao"]:
        video.etapas[etapa] = EtapaRegistro(aprovada_em=1.0)
    servico.store.salvar()


def etapa(servico, nome):
    return next(e for e in servico.detalhe(VID)["etapas"] if e["etapa"] == nome)


def contexto(tmp_path, textos, **extra):
    fim = []
    ctx = ContextoGeracao(
        textos=textos,
        narrador_id=None,
        pasta_saida=tmp_path / "saida",
        progresso=lambda pct: None,
        concluir=lambda erro, arquivos: fim.append((erro, arquivos)),
        cancelado=extra.pop("cancelado", lambda: False),
        **extra,
    )
    return ctx, fim


# ---------- roteiro manual ----------


def test_roteiro_sem_ia_e_manual_e_exige_texto(estudio):
    servico, _ = estudio()
    client = TestClient(criar_app(servico))
    client.post("/api/videos", json={"serie": "jonas", "parte": 1, "titulo": "Jonas"})
    client.post(f"/api/videos/{VID}/etapas/ideia/aprovar")

    assert etapa(servico, "roteiro")["motor"] is None
    assert client.post(f"/api/videos/{VID}/etapas/roteiro/gerar").status_code == 400
    sem_texto = client.post(f"/api/videos/{VID}/etapas/roteiro/aprovar")
    assert sem_texto.status_code == 409 and "texto da narração" in sem_texto.json()["detail"]

    client.patch(f"/api/videos/{VID}", json={"blocos": ["Veio a palavra do Senhor a Jonas."]})
    r = client.post(f"/api/videos/{VID}/etapas/roteiro/aprovar")
    assert r.status_code == 200 and r.json()["etapa_atual"] == "cenas"


def test_erro_antigo_de_roteiro_nao_impede_a_aprovacao_manual(estudio):
    servico, _ = estudio()
    servico.criar_video(serie="jonas", parte=1, titulo="Jonas", formatos=["9:16"])
    servico.aprovar(VID, "ideia")
    servico.atualizar_video(VID, blocos=["texto"])
    servico.store.geracoes["velha"] = Geracao(
        id="velha", video_id=VID, etapa="roteiro", motor="claude", status=GeracaoStatus.ERRO, criada_em=1, heartbeat=1
    )
    assert servico.aprovar(VID, "roteiro")["etapa_atual"] == "cenas"


# ---------- sinal de vida e duplicação ----------


def test_sinal_de_vida_evita_travada_em_bloco_longo(estudio):
    motor = MotorGuarda()
    servico, relogio = estudio({"voxcpm2": motor})
    video_na_narracao(servico)
    servico.gerar(VID, "narracao")
    motor.contextos[0].progresso(0)
    relogio.t += HEARTBEAT_MORTO_S - 10
    motor.contextos[0].sinal()
    relogio.t += 60
    assert etapa(servico, "narracao")["status"] == "gerando"


def test_repetir_travada_cancela_a_anterior(estudio):
    motor = MotorGuarda()
    servico, relogio = estudio({"voxcpm2": motor})
    video_na_narracao(servico)
    primeira = servico.gerar(VID, "narracao")
    motor.contextos[0].progresso(0)
    relogio.t += HEARTBEAT_MORTO_S + 1
    segunda = servico.gerar(VID, "narracao")

    assert [g["id"] for g in servico.geracoes(ativas=True)] == [segunda.id]
    assert motor.contextos[0].cancelado() and not motor.contextos[1].cancelado()
    motor.contextos[0].concluir(None, [])  # conclusão atrasada da antiga é ignorada
    assert servico.store.geracoes[primeira.id].status == GeracaoStatus.CANCELADA


def test_pulsando_envia_sinais_e_para_no_fim(tmp_path):
    sinais = []
    ctx, _ = contexto(tmp_path, [], sinal=lambda: sinais.append(1))
    with pulsando(ctx, intervalo_s=0.01):
        time.sleep(0.2)
    total = len(sinais)
    assert total >= 2
    time.sleep(0.05)
    assert len(sinais) == total


# ---------- reinício ----------


def test_inicio_do_backend_encerra_geracoes_interrompidas(estudio):
    servico, _ = estudio({"voxcpm2": MotorGuarda()})
    video_na_narracao(servico)
    gid = servico.gerar(VID, "narracao").id

    novo, _ = estudio({"voxcpm2": MotorGuarda()})  # mesmo arquivo: simula o reinício
    with TestClient(criar_app(novo)) as client:
        assert client.get("/api/geracoes?ativas=true").json() == []
    assert "reiniciado" in novo.store.geracoes[gid].erro
    assert novo.gerar(VID, "narracao").status == GeracaoStatus.NA_FILA


def test_sse_manda_ressincronizar_depois_do_reinicio():
    bus = Barramento(inicio=5000)
    fluxo = _fluxo_sse(bus, 300)  # id visto antes do reinício
    next(fluxo)  # "retry"
    assert "event: ressincronizar" in next(fluxo)
    bus.publicar("video.atualizado", {"id": VID})
    assert "event: video.atualizado" in next(fluxo)


def test_perdeu_eventos_so_quando_o_historico_nao_alcanca():
    bus = Barramento(limite=3, inicio=100)
    assert not bus.perdeu_eventos(100)
    for _ in range(5):
        bus.publicar("x", {})
    assert not bus.perdeu_eventos(105) and not bus.perdeu_eventos(102)
    assert bus.perdeu_eventos(101) and bus.perdeu_eventos(999)


# ---------- trava da placa ----------


def test_trava_e_exclusiva_e_informa_o_dono(tmp_path):
    trava = TravaGpu(tmp_path / "caches" / "gpu.lock", espera_s=0.01)
    assert trava.dono() is None
    with trava.segurar("imagens moises p0") as ok:
        assert ok and trava.dono() == "imagens moises p0"
        with trava.segurar("outro", cancelado=lambda: True) as segundo:
            assert segundo is False
        assert trava.dono() == "imagens moises p0"
    assert trava.dono() is None


def test_narracao_espera_a_placa_e_so_entao_chama_a_voz(tmp_path):
    trava = TravaGpu(tmp_path / "gpu.lock", espera_s=0.01)
    ordem = []

    class Voz(MotorVoxCPM2):
        def _sintetizar(self, texto, narrador_id, destino, semente=0):
            ordem.append(("voz", trava.dono()))

    ctx, fim = contexto(tmp_path, ["um"])
    motor = Voz(trava=trava, liberar_memoria=lambda: ordem.append("descarregou o Flux"))
    with trava.segurar("pipeline"):
        motor.iniciar(ctx)
        time.sleep(0.15)
        assert ordem == ["descarregou o Flux"]
    esperar(lambda: fim)
    assert ordem[1] == ("voz", "narração (painel)") and fim[0][0] is None


def test_narracao_cancelada_na_espera_nao_chama_a_voz(tmp_path):
    trava = TravaGpu(tmp_path / "gpu.lock", espera_s=0.01)
    cancelar = threading.Event()
    ctx, fim = contexto(tmp_path, ["um"], cancelado=cancelar.is_set)
    with trava.segurar("pipeline"):
        thread = threading.Thread(target=MotorVoxCPM2(trava=trava).executar, args=(ctx,))
        thread.start()
        cancelar.set()
        thread.join(timeout=5)
        assert not thread.is_alive()
    assert fim == []


# ---------- Flux: tempo limite ----------

MUDO = "import sys, time\nfor _ in sys.stdin: time.sleep(60)\n"
LENTO = (
    "import sys, time\nfor _ in sys.stdin:\n    time.sleep(1.5)\n"
    "    print('aviso de biblioteca', flush=True)\n    print('{\"ok\": true}', flush=True)\n"
)


def residente(tmp_path: Path, codigo: str, **extra) -> ProcessoResidente:
    script = tmp_path / "stub.py"
    script.write_text(codigo, encoding="utf-8")
    return ProcessoResidente(comando=[sys.executable, str(script)], cwd=tmp_path, **extra)


def test_flux_mudo_vira_erro_e_o_processo_e_encerrado(tmp_path):
    r = residente(tmp_path, MUDO, timeout_s=0.3)
    ctx, fim = contexto(tmp_path, ["deserto"])
    MotorFlux(r).executar(ctx)
    assert "não respondeu" in fim[0][0]
    assert r._proc is None


def test_flux_nao_conta_o_tempo_em_que_outro_usa_a_placa(tmp_path):
    trava = TravaGpu(tmp_path / "gpu.lock")
    r = residente(tmp_path, LENTO, timeout_s=0.3, trava=trava)
    try:
        with trava.segurar("narração moises p0"):
            assert r.pedir({"prompt": "x"}) == {"ok": True}
    finally:
        r.encerrar()


def test_flux_sem_a_pasta_do_pipeline_explica_o_que_configurar(tmp_path):
    ctx, fim = contexto(tmp_path, ["deserto"])
    MotorFlux(ProcessoResidente(cwd=tmp_path / "nao-existe")).executar(ctx)
    assert "ESTUDIO_PIPELINE" in fim[0][0]


# ---------- demonstração ----------


def esperar(condicao, limite_s=20.0):
    fim = time.time() + limite_s
    while not condicao():
        assert time.time() < fim, "tempo esgotado"
        time.sleep(0.01)


def test_demo_leva_o_video_do_roteiro_as_legendas(estudio):
    servico, _ = estudio({n: MotorDemo(n, espera_s=0) for n in RECEITAS if n != "ffmpeg"})
    servico.criar_video(serie="jonas", parte=1, titulo="Jonas", formatos=["9:16"])
    servico.atualizar_video(VID, blocos=["Veio a palavra do Senhor.", "Jonas fugiu."])
    servico.definir_cenas(VID, [Cena(n=1, prompt="deserto"), Cena(n=2, prompt="mar")])

    for nome in ["ideia", "roteiro", "cenas", "personagens", "imagens", "animacao", "narracao", "legendas"]:
        if nome == "animacao":
            servico.pular(VID, nome)
            continue
        if nome in MOTOR_DA_ETAPA and nome != "roteiro":
            gid = servico.gerar(VID, nome).id
            esperar(lambda: not servico.geracoes(ativas=True))
            assert servico.store.geracoes[gid].erro is None
            assert len(servico.store.geracoes[gid].arquivos) == 2
        servico.aprovar(VID, nome)
    assert servico.detalhe(VID)["etapa_atual"] == "montagem"

    client = TestClient(criar_app(servico))
    imagem = next(g for g in servico.store.geracoes.values() if g.etapa == "imagens")
    r = client.get(f"/api/geracoes/{imagem.id}/arquivos/0")
    assert r.headers["content-type"] == "image/png" and r.content.startswith(b"\x89PNG")
