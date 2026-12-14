from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.armazenamento import Armazenamento
from app.dominio import Cena, EtapaRegistro
from app.eventos import Barramento
from app.main import FRONT_DIST, criar_app
from app.motores import GpuLeitura
from app.servico import EstudioServico


class MotorAceita:
    """Motor de teste: aceita o trabalho e deixa a geração na fila."""

    nome = "flux"

    def iniciar(self, contexto):
        return None


class MotorWav:
    """Motor de teste que conclui na hora, gravando um WAV por bloco (sem chamar o Voice Studio)."""

    nome = "voxcpm2"

    def iniciar(self, contexto):
        contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
        arquivos = []
        for i, _ in enumerate(contexto.textos, start=1):
            destino = contexto.pasta_saida / f"bloco{i:02d}.wav"
            destino.write_bytes(b"RIFF" + b"\x00" * 40)
            arquivos.append(str(destino))
        contexto.concluir(None, arquivos)


@pytest.fixture
def ambiente(tmp_path: Path):
    def montar(motores=None):
        servico = EstudioServico(
            Armazenamento(tmp_path / "estudio.json"),
            Barramento(),
            motores=motores,
            gpu=lambda: GpuLeitura("RTX teste", 8151, 6000, 27, 55),
            voice_studio=lambda: False,
            pasta_audio=tmp_path / "audio",
        )
        return servico, TestClient(criar_app(servico))

    return montar


def criar(client, serie="abraao", parte=1, titulo="Abraão"):
    return client.post("/api/videos", json={"serie": serie, "parte": parte, "titulo": titulo})


def test_criar_video_e_duplicado_retorna_409(ambiente):
    _, client = ambiente()
    r = criar(client)
    assert r.status_code == 201
    assert r.json()["id"] == "abraao/p1"
    assert r.json()["etapa_atual"] == "ideia"
    assert criar(client).status_code == 409


def test_titulo_com_acento_e_gravado_em_utf8(ambiente):
    _, client = ambiente()
    r = client.post("/api/videos", json={"serie": "abraao", "parte": 1, "titulo": "Abraão · Moisés"})
    assert r.status_code == 201
    assert r.json()["titulo"] == "Abraão · Moisés"


def test_serie_invalida_retorna_422(ambiente):
    _, client = ambiente()
    r = client.post("/api/videos", json={"serie": "Abraão Ç!", "parte": 1, "titulo": "x"})
    assert r.status_code == 422


def test_etapa_bloqueada_retorna_409(ambiente):
    _, client = ambiente()
    criar(client)
    r = client.post("/api/videos/abraao/p1/etapas/narracao/gerar")
    assert r.status_code == 409
    assert "anterior" in r.json()["detail"]


def test_etapa_sem_motor_nao_pode_gerar(ambiente):
    _, client = ambiente()
    criar(client)
    r = client.post("/api/videos/abraao/p1/etapas/ideia/gerar")
    assert r.status_code == 400


def liberar_ate_montagem(servico) -> None:
    """Montagem ainda não tem motor conectado: serve para testar o erro explícito."""
    liberar_ate_narracao(servico)
    with servico.store.lock:
        for etapa in ["narracao", "legendas"]:
            servico.store.videos["abraao/p1"].etapas[etapa] = EtapaRegistro(aprovada_em=1.0)


def test_motor_nao_conectado_gera_erro_honesto(ambiente):
    servico, client = ambiente()
    criar(client)
    liberar_ate_montagem(servico)
    r = client.post("/api/videos/abraao/p1/etapas/montagem/gerar")
    assert r.status_code == 200
    assert r.json()["status"] == "erro"
    assert "não está conectado" in r.json()["erro"]
    detalhe = client.get("/api/videos/abraao/p1").json()
    montagem = next(e for e in detalhe["etapas"] if e["etapa"] == "montagem")
    assert montagem["status"] == "erro"
    assert montagem["acao"] == "Reprocessar"


def test_segunda_geracao_com_a_primeira_ativa_retorna_409(ambiente):
    _, client = ambiente(motores={"claude": MotorAceita(), "flux": MotorAceita()})
    criar(client)
    client.post("/api/videos/abraao/p1/etapas/ideia/aprovar")
    assert client.post("/api/videos/abraao/p1/etapas/roteiro/gerar").status_code == 200
    r = client.post("/api/videos/abraao/p1/etapas/roteiro/gerar")
    assert r.status_code == 409
    ativas = client.get("/api/geracoes?ativas=true").json()
    assert len(ativas) == 1 and ativas[0]["status"] == "na_fila"


def test_aprovar_etapa_que_nao_esta_aguardando_retorna_409(ambiente):
    _, client = ambiente(motores={"claude": MotorAceita()})
    criar(client)
    r = client.post("/api/videos/abraao/p1/etapas/roteiro/aprovar")
    assert r.status_code == 409


def test_pular_etapa_nao_opcional_retorna_409(ambiente):
    _, client = ambiente()
    criar(client)
    assert client.post("/api/videos/abraao/p1/etapas/ideia/pular").status_code == 409
    r = client.post("/api/videos/abraao/p1/etapas/animacao/pular")
    assert r.status_code == 200


def test_aprovacao_manual_avanca_etapa_atual(ambiente):
    _, client = ambiente()
    criar(client)
    r = client.post("/api/videos/abraao/p1/etapas/ideia/aprovar")
    assert r.status_code == 200
    assert r.json()["etapa_atual"] == "roteiro"


def test_cancelar_geracao_ativa(ambiente):
    _, client = ambiente(motores={"claude": MotorAceita()})
    criar(client)
    client.post("/api/videos/abraao/p1/etapas/ideia/aprovar")
    gid = client.post("/api/videos/abraao/p1/etapas/roteiro/gerar").json()["id"]
    assert client.post(f"/api/geracoes/{gid}/cancelar").json()["status"] == "cancelada"
    assert client.post(f"/api/geracoes/{gid}/cancelar").status_code == 409


def test_persistencia_sobrevive_a_reinicio(ambiente, tmp_path):
    _, client = ambiente()
    criar(client)
    client.post("/api/videos/abraao/p1/etapas/ideia/aprovar")
    nova = Armazenamento(tmp_path / "estudio.json")
    assert "abraao/p1" in nova.videos
    assert nova.videos["abraao/p1"].etapas["ideia"].aprovada_em is not None


def test_estado_reporta_gpu_e_contagem(ambiente):
    _, client = ambiente()
    criar(client)
    estado = client.get("/api/estado").json()
    assert estado["gpu"]["nome"] == "RTX teste"
    assert estado["videos_por_status"] == {"pronta_para_iniciar": 1}
    assert estado["motores"] == {"voice_studio": False}


@pytest.mark.skipif(not FRONT_DIST.is_dir(), reason="front ainda não compilado (npm run build)")
def test_rota_do_spa_devolve_index_e_api_desconhecida_devolve_json_404(ambiente):
    _, client = ambiente()
    spa = client.get("/videos/abraao/1")
    assert spa.status_code == 200
    assert "text/html" in spa.headers["content-type"]
    api = client.get("/api/nao-existe")
    assert api.status_code == 404
    assert api.headers["content-type"].startswith("application/json")


def liberar_ate_narracao(servico) -> None:
    """Marca as etapas anteriores à narração como concluídas, direto no store (cenário de teste)."""
    with servico.store.lock:
        video = servico.store.videos["abraao/p1"]
        for etapa in ["ideia", "roteiro", "cenas", "personagens", "imagens"]:
            video.etapas[etapa] = EtapaRegistro(aprovada_em=1.0)
        video.etapas["animacao"] = EtapaRegistro(pulada=True)
        servico.store.salvar()


def test_narracao_sem_blocos_retorna_409(ambiente):
    servico, client = ambiente(motores={"voxcpm2": MotorWav()})
    criar(client)
    liberar_ate_narracao(servico)
    r = client.post("/api/videos/abraao/p1/etapas/narracao/gerar")
    assert r.status_code == 409
    assert "Sem texto de narração" in r.json()["detail"]


def test_narracao_com_blocos_gera_serve_wav_e_aprova(ambiente):
    servico, client = ambiente(motores={"voxcpm2": MotorWav()})
    criar(client)
    client.patch("/api/videos/abraao/p1", json={"blocos": ["Primeiro bloco.", "Segundo bloco."]})
    liberar_ate_narracao(servico)

    r = client.post("/api/videos/abraao/p1/etapas/narracao/gerar")
    assert r.status_code == 200, r.text
    geracao = r.json()
    assert geracao["status"] == "ok"
    assert geracao["arquivos"] == [
        f"abraao/p1/narracao/{geracao['id']}/bloco01.wav",
        f"abraao/p1/narracao/{geracao['id']}/bloco02.wav",
    ]
    narracao = next(e for e in client.get("/api/videos/abraao/p1").json()["etapas"] if e["etapa"] == "narracao")
    assert narracao["status"] == "aguardando_aprovacao"

    wav = client.get(f"/api/geracoes/{geracao['id']}/arquivos/0")
    assert wav.status_code == 200 and wav.headers["content-type"] == "audio/wav"
    assert client.get(f"/api/geracoes/{geracao['id']}/arquivos/5").status_code == 404

    assert client.post("/api/videos/abraao/p1/etapas/narracao/aprovar").status_code == 200


class MotorLegendaFake:
    """Motor de legendas de teste: grava um SRT por entrada, sem o Whisper."""

    nome = "whisper"

    def iniciar(self, contexto):
        contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
        arquivos = []
        for i, entrada in enumerate(contexto.entradas, start=1):
            destino = contexto.pasta_saida / f"bloco{i:02d}.srt"
            destino.write_text(f"1\n00:00:00,000 --> 00:00:01,000\n{Path(entrada).name}\n", encoding="utf-8")
            arquivos.append(str(destino))
        contexto.concluir(None, arquivos)


def test_legendas_bloqueadas_antes_da_narracao_aprovada(ambiente):
    servico, client = ambiente(motores={"whisper": MotorLegendaFake()})
    criar(client)
    liberar_ate_narracao(servico)
    r = client.post("/api/videos/abraao/p1/etapas/legendas/gerar")
    assert r.status_code == 409


def test_legendas_usam_wav_da_narracao_aprovada(ambiente):
    servico, client = ambiente(motores={"voxcpm2": MotorWav(), "whisper": MotorLegendaFake()})
    criar(client)
    client.patch("/api/videos/abraao/p1", json={"blocos": ["Primeiro.", "Segundo."]})
    liberar_ate_narracao(servico)
    assert client.post("/api/videos/abraao/p1/etapas/narracao/gerar").json()["status"] == "ok"
    assert client.post("/api/videos/abraao/p1/etapas/narracao/aprovar").status_code == 200

    r = client.post("/api/videos/abraao/p1/etapas/legendas/gerar")
    assert r.status_code == 200, r.text
    leg = r.json()
    assert leg["status"] == "ok" and leg["motor"] == "whisper"
    assert [Path(a).suffix for a in leg["arquivos"]] == [".srt", ".srt"]
    srt = client.get(f"/api/geracoes/{leg['id']}/arquivos/1")
    assert srt.status_code == 200
    assert srt.headers["content-type"].startswith("application/x-subrip")
    assert "bloco02.wav" in srt.text  # o fake grava o nome do WAV de entrada correspondente


class MotorImagemFake:
    """Motor Flux de teste: grava um PNG fake por prompt."""

    nome = "flux"

    def iniciar(self, contexto):
        contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
        arquivos = []
        for i, _ in enumerate(contexto.textos, start=1):
            destino = contexto.pasta_saida / f"cena{i:02d}.png"
            destino.write_bytes(b"\x89PNG")
            arquivos.append(str(destino))
        contexto.concluir(None, arquivos)


def pendente_em_imagens(servico) -> None:
    """Imagens fica pendente (liberar_ate_narracao já a marca como aprovada)."""
    with servico.store.lock:
        servico.store.videos["abraao/p1"].etapas.pop("imagens", None)
        servico.store.salvar()


def test_imagens_exigem_cenas_com_prompt(ambiente):
    servico, client = ambiente(motores={"flux": MotorImagemFake()})
    criar(client)
    liberar_ate_narracao(servico)
    pendente_em_imagens(servico)
    r = client.post("/api/videos/abraao/p1/etapas/imagens/gerar")
    assert r.status_code == 409
    assert "prompt de imagem" in r.json()["detail"]


def test_imagens_geradas_a_partir_dos_prompts_das_cenas(ambiente):
    servico, client = ambiente(motores={"flux": MotorImagemFake()})
    criar(client)
    liberar_ate_narracao(servico)
    pendente_em_imagens(servico)
    r = client.put(
        "/api/videos/abraao/p1/cenas",
        json=[{"n": 2, "frase": "segunda", "prompt": "estrelas"}, {"n": 1, "frase": "primeira", "prompt": "deserto"}],
    )
    assert r.status_code == 200
    assert [c["n"] for c in r.json()["cenas"]] == [1, 2]  # ordenadas por número

    g = client.post("/api/videos/abraao/p1/etapas/imagens/gerar")
    assert g.status_code == 200 and g.json()["status"] == "ok"
    assert [Path(a).name for a in g.json()["arquivos"]] == ["cena01.png", "cena02.png"]
    imagens = next(e for e in client.get("/api/videos/abraao/p1").json()["etapas"] if e["etapa"] == "imagens")
    assert imagens["status"] == "aguardando_aprovacao"


def test_cenas_com_numero_repetido_retornam_400(ambiente):
    _, client = ambiente()
    criar(client)
    r = client.put(
        "/api/videos/abraao/p1/cenas",
        json=[{"n": 1, "prompt": "a"}, {"n": 1, "prompt": "b"}],
    )
    assert r.status_code == 400


def test_arquivo_fora_da_pasta_de_audio_nao_e_servido(ambiente):
    servico, client = ambiente(motores={"voxcpm2": MotorWav()})
    criar(client)
    from app.dominio import Geracao, GeracaoStatus

    with servico.store.lock:
        servico.store.geracoes["x1"] = Geracao(
            id="x1",
            video_id="abraao/p1",
            etapa="narracao",
            motor="voxcpm2",
            status=GeracaoStatus.OK,
            criada_em=1,
            heartbeat=1,
            arquivos=["../segredo.txt"],
        )
    assert client.get("/api/geracoes/x1/arquivos/0").status_code == 404


def test_video_inexistente_retorna_404(ambiente):
    _, client = ambiente()
    assert client.get("/api/videos/nada/p9").status_code == 404


def test_erro_do_motor_aparece_em_erros_e_no_barramento(ambiente):
    servico, client = ambiente()
    criar(client)
    liberar_ate_montagem(servico)
    client.post("/api/videos/abraao/p1/etapas/montagem/gerar")
    assert len(client.get("/api/erros").json()) == 1
    tipos = [t for _, t, _ in servico.bus.desde(0, 0)]
    assert "erro.novo" in tipos and "video.atualizado" in tipos


def test_fila_aprovacao_lista_video_aguardando(ambiente):
    servico, client = ambiente()
    criar(client)
    assert client.get("/api/fila-aprovacao").json() == []
    with servico.store.lock:
        video = servico.store.videos["abraao/p1"]
        video.cenas = [Cena(n=1, pronta=True)]
        servico.store.salvar()
    fila = client.get("/api/fila-aprovacao").json()
    assert fila[0]["video_id"] == "abraao/p1"
    assert fila[0]["etapa"] == "ideia"
