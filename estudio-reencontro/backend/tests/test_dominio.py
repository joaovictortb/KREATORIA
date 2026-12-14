from app.dominio import (
    HEARTBEAT_MORTO_S,
    SLA_FILA_S,
    Cena,
    EtapaRegistro,
    EtapaStatus,
    Geracao,
    GeracaoStatus,
    derivar_situacao,
)

AGORA = 10_000.0


def gen(status: GeracaoStatus, *, criada=AGORA, heartbeat=AGORA, progresso=0.0, erro=None) -> Geracao:
    return Geracao(
        id="g1",
        video_id="abraao/p1",
        etapa="imagens",
        motor="flux",
        status=status,
        criada_em=criada,
        heartbeat=heartbeat,
        progresso_pct=progresso,
        erro=erro,
    )


def situar(registro=None, anterior_ok=True, geracoes=None, cenas=None):
    return derivar_situacao(
        registro=registro or EtapaRegistro(),
        anterior_ok=anterior_ok,
        geracoes=geracoes or [],
        cenas=cenas or [],
        agora=AGORA,
    )


def test_pulada_tem_prioridade_sobre_tudo():
    s = situar(registro=EtapaRegistro(pulada=True), anterior_ok=False)
    assert s.status == EtapaStatus.PULADA


def test_aprovada():
    s = situar(registro=EtapaRegistro(aprovada_em=AGORA))
    assert s.status == EtapaStatus.APROVADA


def test_bloqueada_quando_anterior_nao_aprovada():
    s = situar(anterior_ok=False)
    assert s.status == EtapaStatus.BLOQUEADA
    assert "anterior" in s.motivo


def test_pronta_sem_geracao_e_sem_cenas():
    assert situar().status == EtapaStatus.PRONTA


def test_gerando_com_heartbeat_fresco():
    s = situar(geracoes=[gen(GeracaoStatus.RODANDO, heartbeat=AGORA - 5, progresso=42)])
    assert s.status == EtapaStatus.GERANDO
    assert "42%" in s.motivo


def test_rodando_sem_heartbeat_ha_muito_tempo_fica_travada():
    s = situar(geracoes=[gen(GeracaoStatus.RODANDO, heartbeat=AGORA - HEARTBEAT_MORTO_S - 1)])
    assert s.status == EtapaStatus.TRAVADA
    assert s.acao == "Cancelar e repetir"


def test_na_fila_dentro_do_sla():
    s = situar(geracoes=[gen(GeracaoStatus.NA_FILA, criada=AGORA - 10)])
    assert s.status == EtapaStatus.NA_FILA


def test_na_fila_acima_do_sla_e_sem_sinal_fica_travada():
    mudo = AGORA - HEARTBEAT_MORTO_S - 1
    s = situar(geracoes=[gen(GeracaoStatus.NA_FILA, criada=AGORA - SLA_FILA_S - 1, heartbeat=mudo)])
    assert s.status == EtapaStatus.TRAVADA


def test_espera_longa_pela_placa_com_sinal_continua_na_fila():
    s = situar(geracoes=[gen(GeracaoStatus.NA_FILA, criada=AGORA - SLA_FILA_S - 1, heartbeat=AGORA - 5)])
    assert s.status == EtapaStatus.NA_FILA


def test_ultima_geracao_com_erro():
    s = situar(geracoes=[gen(GeracaoStatus.ERRO, erro="ffmpeg código 1")])
    assert s.status == EtapaStatus.ERRO
    assert s.motivo == "ffmpeg código 1"
    assert s.acao == "Reprocessar"


def test_aguardando_quando_todas_cenas_prontas():
    cenas = [Cena(n=1, pronta=True), Cena(n=2, pronta=True)]
    assert situar(cenas=cenas).status == EtapaStatus.AGUARDANDO


def test_cenas_parciais_nao_aguardam_aprovacao():
    cenas = [Cena(n=1, pronta=True), Cena(n=2, pronta=False)]
    assert situar(cenas=cenas).status == EtapaStatus.PRONTA


def test_geracao_ok_mais_recente_nao_e_erro_mesmo_com_erro_antigo():
    antiga_erro = gen(GeracaoStatus.ERRO, criada=AGORA - 100, erro="x")
    recente_ok = gen(GeracaoStatus.OK, criada=AGORA - 10)
    s = situar(geracoes=[recente_ok, antiga_erro])
    assert s.status == EtapaStatus.AGUARDANDO


def test_geracao_ok_deixa_etapa_aguardando_aprovacao():
    s = situar(geracoes=[gen(GeracaoStatus.OK)])
    assert s.status == EtapaStatus.AGUARDANDO
