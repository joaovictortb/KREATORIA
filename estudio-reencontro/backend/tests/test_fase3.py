"""Fase 3: eventos que bastam para atualizar a tela, contadores, erros pendentes e tempo medido."""

import pytest
from fastapi.testclient import TestClient

from app.armazenamento import Armazenamento
from app.dominio import Cena, Geracao, GeracaoStatus
from app.eventos import Barramento
from app.main import criar_app
from app.servico import EstudioServico

VID = "jonas/p1"


class Manual:
    nome = "flux"

    def iniciar(self, contexto):
        contexto.pasta_saida.mkdir(parents=True, exist_ok=True)
        self.ctx = contexto

    def entregar(self, i):
        t = self.ctx.lista()[i]
        destino = self.ctx.destino(t, "cena", ".png")
        destino.write_bytes(b"x")
        self.ctx.entregar(t, str(destino), {})


@pytest.fixture
def ambiente(tmp_path):
    motor = Manual()
    servico = EstudioServico(
        Armazenamento(tmp_path / "estudio.db"),
        Barramento(),
        motores={"flux": motor},
        gpu=lambda: None,
        voice_studio=lambda: True,
        pasta_audio=tmp_path / "audio",
    )
    servico.criar_video(serie="jonas", parte=1, titulo="Jonas e o mar", formatos=["9:16"])
    servico.atualizar_video(VID, blocos=["Um."])
    servico.definir_cenas(VID, [Cena(n=1, frase="Um.", prompt="a"), Cena(n=2, frase="Dois.", prompt="b")])
    for etapa in ("ideia", "roteiro", "cenas", "personagens"):
        servico.aprovar(VID, etapa)
    return servico, motor


def eventos(servico, desde):
    return [(tipo, dados) for _, tipo, dados in servico.bus.desde(desde, 0)]


def test_progresso_chega_completo_e_so_a_mudanca_de_situacao_pede_leitura(ambiente):
    servico, motor = ambiente
    gid = servico.gerar(VID, "imagens").id
    inicio = servico.bus.ultimo_id
    motor.ctx.progresso(0)
    assert [t for t, _ in eventos(servico, inicio)] == ["geracao.progresso", "video.atualizado"]

    motor.entregar(0)
    inicio = servico.bus.ultimo_id
    motor.ctx.progresso(50)
    ((tipo, dados),) = eventos(servico, inicio)
    assert tipo == "geracao.progresso"
    assert dados == {"id": gid, "video_id": VID, "etapa": "imagens", "pct": 50, "total": 2, "entregues": 1}
    frente = next(f for f in servico.detalhe(VID)["frentes"] if f["etapa"] == "imagens")
    assert frente["rodando"] == {"id": gid, "progresso_pct": 50}


def test_aviso_de_fim_traz_o_nome_do_video(ambiente):
    servico, motor = ambiente
    servico.gerar(VID, "imagens")
    inicio = servico.bus.ultimo_id
    motor.ctx.concluir("sem memória", [])
    erro = next(d for t, d in eventos(servico, inicio) if t == "erro.novo")
    assert erro["titulo"] == "Jonas e o mar" and erro["erro"] == "sem memória"


def test_erro_resolvido_sai_da_lista_e_fica_no_historico(ambiente):
    servico, motor = ambiente
    with TestClient(criar_app(servico)) as client:
        servico.gerar(VID, "imagens")
        motor.ctx.concluir("sem memória", [])
        assert client.get("/api/erros").json()[0]["titulo"] == "Jonas e o mar"
        assert client.get("/api/resumo").json()["erros"] == 1

        servico.gerar(VID, "imagens")
        assert client.get("/api/resumo").json() == {
            "videos": 1,
            "aguardando": 0,
            "erros": 0,
            "rodando": 1,
            "na_fila": 0,
        }
        motor.entregar(0)
        motor.entregar(1)
        motor.ctx.concluir(None, [])
        assert client.get("/api/erros").json() == []
        assert len(client.get("/api/erros?todos=true").json()) == 1
        assert client.get("/api/resumo").json()["aguardando"] == 1
        assert client.get("/api/maquina").json() == {"gpu": None, "voice_studio": True}


def test_video_arquivado_nao_conta(ambiente):
    servico, motor = ambiente
    servico.gerar(VID, "imagens")
    motor.ctx.concluir("falhou", [])
    servico.atualizar_video(VID, arquivado=True)
    assert servico.erros() == [] and servico.resumo()["videos"] == 0


def test_tempo_por_item_so_com_medicoes_suficientes(ambiente):
    servico, _ = ambiente
    for i, segundos in enumerate((10, 20, 60)):
        servico.gerar(VID, "imagens") if i == 0 else None
        assert servico.andamento()[0]["rodando"][0]["tempo_medido"] is None
        servico.store.geracoes[f"m{i}"] = Geracao(
            id=f"m{i}",
            video_id=VID,
            etapa="imagens",
            motor="flux",
            status=GeracaoStatus.OK,
            criada_em=i,
            heartbeat=i,
            iniciada_em=100.0,
            fim=100.0 + segundos * 2,
            alvos=["a", "b"],
        )
    assert servico.andamento()[0]["rodando"][0]["tempo_medido"] == {"por_item_s": 20.0, "medicoes": 3}
