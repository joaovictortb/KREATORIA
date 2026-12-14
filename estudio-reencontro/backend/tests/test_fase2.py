"""Fase 2: banco SQLite, fila por recurso, etapas em paralelo, lote e retomada depois de reiniciar."""

import json
import threading
import time

import pytest
from fastapi.testclient import TestClient

from app.armazenamento import Armazenamento
from app.contexto import ContextoGeracao
from app.dominio import (
    DEPENDE_DE,
    ETAPAS,
    HEARTBEAT_MORTO_S,
    SLA_FILA_S,
    Cena,
    EtapaRegistro,
    GeracaoStatus,
    dependentes,
)
from app.eventos import Barramento
from app.fila import MAX_FURADAS, PLACA, PROCESSADOR, Fila, Pedido
from app.main import criar_app
from app.servico import ErroDominio, EstudioServico


def esperar(condicao, limite_s=10.0):
    fim = time.monotonic() + limite_s
    while not condicao():
        assert time.monotonic() < fim, "demorou demais"
        time.sleep(0.01)


class MotorPorta:
    """Motor em thread que trabalha até o teste abrir a porta. Anota a ordem em que cada um começou."""

    def __init__(self, nome, ordem):
        self.nome, self.ordem, self.porta = nome, ordem, threading.Event()
        self.contextos = []

    def iniciar(self, contexto):
        raise AssertionError("a fila deve chamar `executar`")

    def executar(self, contexto):
        self.contextos.append(contexto)
        self.ordem.append(self.nome)
        contexto.progresso(0)
        assert self.porta.wait(10)
        contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
        feitos = []
        for t in contexto.lista():
            if contexto.cancelado():
                return
            destino = contexto.destino(t, "x", ".bin")
            destino.write_bytes(b"x")
            contexto.entregar(t, str(destino), {})
            feitos.append(str(destino))
        contexto.concluir(None, feitos)


@pytest.fixture
def estudio(tmp_path):
    abertos = []

    def montar(motores, **extra):
        servico = EstudioServico(
            Armazenamento(tmp_path / "estudio.json"),
            Barramento(),
            motores=motores,
            gpu=lambda: None,
            voice_studio=lambda: False,
            pasta_audio=tmp_path / "audio",
            **extra,
        )
        abertos.append(motores)
        return servico

    yield montar
    for motores in abertos:
        for m in motores.values():
            if isinstance(m, MotorPorta):
                m.porta.set()


def criar(servico, serie, ate="personagens"):
    """Vídeo com texto e cenas, aprovado até `ate`."""
    servico.criar_video(serie=serie, parte=1, titulo=serie.title(), formatos=["9:16"])
    vid = f"{serie}/p1"
    servico.atualizar_video(vid, blocos=["Um.", "Dois."])
    servico.definir_cenas(vid, [Cena(n=1, frase="Um.", prompt="a"), Cena(n=2, frase="Dois.", prompt="b")])
    for etapa in ETAPAS[: ETAPAS.index(ate) + 1]:
        servico.aprovar(vid, etapa)
    return vid


def status(servico, vid, nome):
    return next(e for e in servico.detalhe(vid)["etapas"] if e["etapa"] == nome)


# ---------- dependências ----------


def test_dependencias_vem_sempre_antes_na_ordem():
    for etapa, precisa in DEPENDE_DE.items():
        assert all(ETAPAS.index(p) < ETAPAS.index(etapa) for p in precisa)
    assert set(DEPENDE_DE) == set(ETAPAS)
    assert "imagens" not in dependentes("narracao") and "narracao" not in dependentes("imagens")
    assert "montagem" in dependentes("narracao") and "montagem" in dependentes("imagens")


def test_narracao_anda_enquanto_as_cenas_ainda_sao_feitas(estudio):
    servico = estudio({"voxcpm2": MotorPorta("voxcpm2", [])})
    vid = criar(servico, "jonas", ate="roteiro")
    assert {f["etapa"] for f in servico.detalhe(vid)["frentes"]} == {"cenas", "narracao"}
    assert servico.gerar(vid, "narracao").status in (GeracaoStatus.NA_FILA, GeracaoStatus.RODANDO)
    assert servico.aprovar(vid, "cenas")["etapa_atual"] == "personagens"


def test_montagem_espera_os_dois_ramos(estudio):
    servico = estudio({})
    vid = criar(servico, "jonas")
    video = servico.store.videos[vid]
    for etapa in ("imagens", "animacao"):
        video.etapas[etapa] = EtapaRegistro(aprovada_em=1.0)
    assert status(servico, vid, "montagem")["status"] == "bloqueada"
    for etapa in ("narracao", "legendas"):
        video.etapas[etapa] = EtapaRegistro(aprovada_em=1.0)
    assert status(servico, vid, "montagem")["status"] == "pronta_para_iniciar"


def test_reabrir_imagens_nao_desfaz_a_narracao(estudio):
    servico = estudio({})
    vid = criar(servico, "jonas")
    for etapa in ("imagens", "animacao", "narracao", "legendas", "montagem"):
        servico.store.videos[vid].etapas[etapa] = EtapaRegistro(aprovada_em=1.0)
    servico.reabrir(vid, "imagens")
    feitas = set(servico.store.videos[vid].etapas)
    assert {"narracao", "legendas"} <= feitas and not {"imagens", "animacao", "montagem"} & feitas


# ---------- fila ----------


def test_uma_por_vez_na_placa_e_processador_em_paralelo(estudio):
    ordem = []
    flux, voz, whisper = (MotorPorta(n, ordem) for n in ("flux", "voxcpm2", "whisper"))
    servico = estudio({"flux": flux, "voxcpm2": voz, "whisper": whisper})
    a, b = criar(servico, "jonas"), criar(servico, "rute")
    audio = servico.pasta_audio / "a.wav"
    audio.parent.mkdir(parents=True, exist_ok=True)
    audio.write_bytes(b"x")

    servico.gerar(a, "imagens")
    servico.gerar(a, "narracao")
    esperar(lambda: ordem == ["flux"])
    assert status(servico, a, "narracao")["motivo"] == "1º na fila (placa de vídeo)"

    # O vídeo b já tem narração: a legenda usa o processador e não espera a placa.
    voz.porta.set()
    flux.porta.set()
    esperar(lambda: not servico.geracoes(ativas=True))
    flux.porta.clear()
    servico.gerar(b, "imagens")
    servico.aprovar(a, "narracao", continuar=True)
    esperar(lambda: ordem == ["flux", "voxcpm2", "flux", "whisper"])
    andamento = {r["recurso"]: r for r in servico.andamento()}
    assert [g["motor"] for g in andamento[PLACA]["rodando"]] == ["flux"]
    assert [g["motor"] for g in andamento[PROCESSADOR]["rodando"]] == ["whisper"]


def pedido(gid, motor, registro):
    class Motor:
        def iniciar(self, _ctx):
            registro.append(gid)

    ctx = ContextoGeracao(
        textos=[],
        narrador_id=None,
        pasta_saida=None,
        progresso=lambda _p: None,
        concluir=lambda _e, _a: None,
        cancelado=lambda: False,
    )
    return Pedido(gid=gid, motor_nome=motor, motor=Motor(), contexto=ctx)


def test_fila_agrupa_por_motor_mas_ninguem_espera_para_sempre():
    feitos = []
    fila = Fila(threading.RLock(), processador=1)
    fila.entrar(pedido("f0", "flux", feitos))
    fila.entrar(pedido("voz", "voxcpm2", feitos))
    for i in range(1, 8):
        fila.entrar(pedido(f"f{i}", "flux", feitos))
    previsto = fila.retrato()[0]["esperando"]
    while len(feitos) < 9:
        fila.sair(feitos[-1])
    assert feitos[1:] == previsto  # a posição mostrada na tela é a ordem real
    assert feitos.index("voz") == 1 + MAX_FURADAS


def test_passar_na_frente_vence_o_agrupamento():
    feitos = []
    fila = Fila(threading.RLock(), processador=1)
    for gid, motor in (("f0", "flux"), ("f1", "flux"), ("v", "voxcpm2")):
        fila.entrar(pedido(gid, motor, feitos))
    assert fila.priorizar("v") and not fila.priorizar("f0")  # f0 já começou
    assert fila.posicao("v") == (1, PLACA)
    fila.sair("f0")
    assert feitos == ["f0", "v"]


def test_cancelar_quem_espera_nao_chama_o_motor(estudio):
    ordem = []
    flux, voz = MotorPorta("flux", ordem), MotorPorta("voxcpm2", ordem)
    servico = estudio({"flux": flux, "voxcpm2": voz})
    vid = criar(servico, "jonas")
    servico.gerar(vid, "imagens")
    gid = servico.gerar(vid, "narracao").id
    servico.cancelar_geracao(gid)
    flux.porta.set()
    esperar(lambda: not servico.fila.retrato()[0]["rodando"])
    assert ordem == ["flux"]


def test_vaga_so_abre_quando_o_motor_cancelado_para(estudio):
    ordem = []
    flux, voz = MotorPorta("flux", ordem), MotorPorta("voxcpm2", ordem)
    servico = estudio({"flux": flux, "voxcpm2": voz})
    vid = criar(servico, "jonas")
    gid = servico.gerar(vid, "imagens").id
    esperar(lambda: ordem == ["flux"])
    servico.gerar(vid, "narracao")
    servico.cancelar_geracao(gid)
    assert servico.andamento()[0]["rodando"][0]["status"] == "cancelada" and ordem == ["flux"]
    flux.porta.set()
    esperar(lambda: ordem == ["flux", "voxcpm2"])


def test_motor_que_quebra_nao_prende_a_vaga(estudio):
    class Quebrado:
        nome = "flux"

        def executar(self, _ctx):
            raise RuntimeError("placa sumiu")

    ordem = []
    servico = estudio({"flux": Quebrado(), "voxcpm2": MotorPorta("voxcpm2", ordem)})
    vid = criar(servico, "jonas")
    gid = servico.gerar(vid, "imagens").id
    servico.gerar(vid, "narracao")
    esperar(lambda: ordem == ["voxcpm2"])
    assert servico.store.geracoes[gid].erro == "placa sumiu"


def test_esperar_muito_na_fila_nao_vira_travada(tmp_path):
    relogio = [1000.0]
    ordem = []
    flux, voz = MotorPorta("flux", ordem), MotorPorta("voxcpm2", ordem)
    servico = EstudioServico(
        Armazenamento(tmp_path / "e.db"),
        Barramento(),
        motores={"flux": flux, "voxcpm2": voz},
        relogio=lambda: relogio[0],
        gpu=lambda: None,
        voice_studio=lambda: False,
        pasta_audio=tmp_path / "audio",
    )
    vid = criar(servico, "jonas")
    servico.gerar(vid, "imagens")
    servico.gerar(vid, "narracao")
    relogio[0] += SLA_FILA_S + HEARTBEAT_MORTO_S + 10
    assert status(servico, vid, "narracao")["status"] == "na_fila"
    flux.porta.set()
    voz.porta.set()
    esperar(lambda: not servico.geracoes(ativas=True))


# ---------- refazer enquanto gera ----------


def test_refazer_um_item_enquanto_os_outros_saem(estudio):
    class Manual:
        nome = "flux"

        def __init__(self):
            self.contextos = []

        def iniciar(self, contexto):
            contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
            self.contextos.append(contexto)

        def entregar(self, ctx, i):
            t = ctx.lista()[i]
            destino = ctx.destino(t, "cena", ".png")
            destino.write_bytes(b"x")
            ctx.entregar(t, str(destino), {})

    motor = Manual()
    servico = estudio({"flux": motor})
    vid = criar(servico, "jonas")
    primeira, segunda = (c.id for c in servico.store.videos[vid].cenas)
    servico.gerar(vid, "imagens")
    motor.entregar(motor.contextos[0], 0)

    with pytest.raises(ErroDominio, match="já está sendo gerado"):
        servico.gerar(vid, "imagens", itens=[segunda])
    with pytest.raises(ErroDominio):
        servico.gerar(vid, "imagens")
    servico.gerar(vid, "imagens", itens=[primeira])
    assert [g["faltam"] for g in servico.detalhe(vid)["gerando"]["imagens"]] == [[segunda], [primeira]]

    motor.entregar(motor.contextos[0], 1)
    motor.contextos[0].concluir(None, [])
    assert status(servico, vid, "imagens")["status"] != "aguardando_aprovacao"  # a 2ª ainda não terminou
    motor.entregar(motor.contextos[1], 0)
    motor.contextos[1].concluir(None, [])
    assert status(servico, vid, "imagens")["status"] == "aguardando_aprovacao"
    assert len(servico.detalhe(vid)["materiais"]["imagens"][0]["tomadas"]) == 2


# ---------- lote e continuar ----------


def test_lote_poe_tudo_na_fila_e_respeita_aprovacoes(estudio):
    ordem = []
    motores = {n: MotorPorta(n, ordem) for n in ("flux", "voxcpm2", "whisper")}
    servico = estudio(motores)
    videos = [criar(servico, s) for s in ("jonas", "rute")]
    with TestClient(criar_app(servico)) as client:
        r = client.post("/api/producao", json={"videos": videos}).json()
        assert len(r["iniciadas"]) == 4 and r["avisos"] == []
        assert client.post("/api/producao", json={"videos": videos}).json()["iniciadas"] == []  # não duplica
        esperando = client.get("/api/producao").json()[0]["esperando"]
        assert [g["motor"] for g in esperando] == ["flux", "voxcpm2", "voxcpm2"]
        ultimo = esperando[-1]["id"]
        assert client.post(f"/api/geracoes/{ultimo}/priorizar").json()[0]["esperando"][0]["id"] == ultimo
        for m in motores.values():
            m.porta.set()
        esperar(lambda: not servico.geracoes(ativas=True))
        assert len(client.get("/api/fila-aprovacao").json()) == 4  # os dois ramos de cada vídeo
        assert "whisper" not in ordem  # legenda só depois do OK na narração


def test_aprovar_e_continuar_segue_o_mesmo_ramo(estudio):
    ordem = []
    motores = {n: MotorPorta(n, ordem) for n in ("voxcpm2", "whisper")}
    servico = estudio(motores)
    vid = criar(servico, "jonas")
    motores["voxcpm2"].porta.set()
    servico.gerar(vid, "narracao")
    esperar(lambda: not servico.geracoes(ativas=True))
    r = servico.aprovar(vid, "narracao", continuar=True)
    assert r["proxima"] == "legendas" and r["iniciadas"] == [{"video_id": vid, "etapa": "legendas"}]


def test_continuar_explica_o_que_nao_deu_para_iniciar(estudio):
    servico = estudio({})
    vid = criar(servico, "jonas")
    servico.store.videos[vid].etapas["imagens"] = EtapaRegistro(aprovada_em=1.0)
    r = servico.produzir([vid])
    assert any("Animação" in a and "movimento" in a for a in r["avisos"])


# ---------- reinício ----------


def test_fila_continua_depois_de_reiniciar(estudio):
    ordem = []
    presos = {"flux": MotorPorta("flux", ordem), "voxcpm2": MotorPorta("voxcpm2", ordem)}
    servico = estudio(presos)
    vid = criar(servico, "jonas")
    rodando = servico.gerar(vid, "imagens").id
    esperando = servico.gerar(vid, "narracao").id
    esperar(lambda: servico.store.geracoes[rodando].status == GeracaoStatus.RODANDO)

    voz = MotorPorta("voxcpm2", ordem)
    voz.porta.set()
    novo = estudio({"voxcpm2": voz})  # mesmo arquivo: simula o reinício
    with TestClient(criar_app(novo)):
        assert "reiniciado" in novo.store.geracoes[rodando].erro
        esperar(lambda: novo.store.geracoes[esperando].status == GeracaoStatus.OK)
        assert status(novo, vid, "narracao")["status"] == "aguardando_aprovacao"


# ---------- banco ----------


def test_converte_o_json_antigo_e_preserva_o_original(tmp_path):
    antigo = tmp_path / "estudio.json"
    video = {"id": "jonas/p1", "serie": "jonas", "parte": 1, "titulo": "Jonas", "criado_em": 1}
    texto = json.dumps({"schema": 1, "videos": {"jonas/p1": video}, "geracoes": {}})
    antigo.write_text(texto, encoding="utf-8")
    store = Armazenamento(antigo)
    store.videos["jonas/p1"].titulo = "Mudou"
    store.salvar(store.videos["jonas/p1"])
    assert Armazenamento(antigo).videos["jonas/p1"].titulo == "Mudou"  # não reconverte por cima
    assert antigo.read_text(encoding="utf-8") == texto


def test_json_estragado_nao_vira_banco_vazio(tmp_path):
    antigo = tmp_path / "estudio.json"
    antigo.write_text('{"schema": 1, "videos": {', encoding="utf-8")
    for _ in range(2):  # a segunda abertura também precisa recusar
        with pytest.raises(ValueError):
            Armazenamento(antigo)


def test_ordem_dos_videos_nao_muda_ao_reabrir(tmp_path):
    from app.dominio import Video

    store = Armazenamento(tmp_path / "e.db")
    for i in (1, 2, 3):
        store.videos[f"a/p{i}"] = Video(id=f"a/p{i}", serie="a", parte=i, titulo="t", criado_em=i)
    store.salvar()
    store.videos["a/p1"].titulo = "regravado"
    store.salvar()
    assert list(Armazenamento(tmp_path / "e.db").videos) == ["a/p1", "a/p2", "a/p3"]


def test_grava_so_o_que_mudou(tmp_path):
    from app.dominio import Video

    store = Armazenamento(tmp_path / "e.db")
    for i in (1, 2):
        store.videos[f"a/p{i}"] = Video(id=f"a/p{i}", serie="a", parte=i, titulo="t", criado_em=1)
    store.salvar()
    antes = store._db.total_changes
    store.videos["a/p1"].titulo = "novo"
    store.salvar()
    assert store._db.total_changes == antes + 1
