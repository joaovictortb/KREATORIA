"""Fase 4: modelos de estilo. Aplicar, herdar, avisar o que ficou antigo e não mexer no visual aprovado."""

import json
import os
import subprocess
import sqlite3
import sys

import pytest
from fastapi.testclient import TestClient

from app.amostra import Amostras, ErroAmostra
from app.armazenamento import Armazenamento
from app.config import PASTA_PIPELINE
from app.dominio import Cena, Visual
from app.estilos import PRONTOS, SEM_TEXTO, prompt_final
from app.eventos import Barramento
from app.main import criar_app
from app.pipeline import PONTES
from app.servico import EstudioServico

VID = "jonas/p1"
ENTRADA = {
    "nome": "Meu estilo",
    "visual": {
        "imagem": "ink drawing",
        "cor_destaque": "#112233",
        "cor_texto": "#FFFFFF",
        "fonte": "segoe",
        "legenda": 1.1,
        "fusao": 0.3,
        "musica_lufs": -28,
    },
    "camera": "pan",
    "intervalo_blocos": 0.5,
    "narrador_id": None,
}


class Pronto:
    """Motor que entrega na hora e guarda os textos recebidos."""

    def __init__(self, nome):
        self.nome, self.textos = nome, []

    def iniciar(self, ctx):
        self.textos += ctx.textos
        ctx.pasta_saida.mkdir(parents=True, exist_ok=True)
        ctx.progresso(0)
        arquivos = []
        for t in ctx.lista():
            destino = ctx.destino(t, "item", ".png")
            destino.write_bytes(b"x")
            ctx.entregar(t, str(destino), {})
            arquivos.append(str(destino))
        ctx.concluir(None, arquivos)


@pytest.fixture
def ambiente(tmp_path):
    flux = Pronto("flux")
    servico = EstudioServico(
        Armazenamento(tmp_path / "estudio.db"),
        Barramento(),
        motores={"flux": flux},
        gpu=lambda: None,
        voice_studio=lambda: True,
        pasta_audio=tmp_path / "audio",
    )
    servico.criar_video(serie="jonas", parte=1, titulo="Jonas", formatos=["9:16"])
    servico.atualizar_video(VID, blocos=["Um."])
    servico.definir_cenas(VID, [Cena(n=1, frase="Um.", prompt="a boat")])
    for etapa in ("ideia", "roteiro", "cenas", "personagens"):
        servico.aprovar(VID, etapa)
    return servico, flux, TestClient(criar_app(servico))


def test_estilo_troca_o_final_do_prompt_em_vez_de_somar():
    for final in (
        ". epic biblical oil painting, cinematic composition, no text, no letters, no signature",
        ". Epic biblical oil painting, cinematic composition.",
    ):
        assert prompt_final("A boat" + final, "watercolor.") == f"A boat. watercolor, {SEM_TEXTO}"
        assert prompt_final("A boat" + final, "") == "A boat" + final
    assert prompt_final("", "watercolor") == ""


def test_aplicar_muda_o_prompt_e_avisa_o_que_ficou_antigo(ambiente):
    servico, flux, client = ambiente
    servico.gerar(VID, "imagens")
    servico.aprovar(VID, "imagens")
    r = client.post("/api/estilos/aquarela/aplicar", json={"videos": [VID]}).json()
    assert r["aplicados"] == [VID]
    assert "Imagens" in r["avisos"][0] and "reabra Imagens" in r["avisos"][0]
    detalhe = client.get(f"/api/videos/{VID}").json()
    assert detalhe["estilo_id"] == "aquarela"
    assert next(e for e in detalhe["etapas"] if e["etapa"] == "imagens")["status"] == "aprovada"  # nada reabre sozinho

    servico.reabrir(VID, "imagens")
    servico.gerar(VID, "imagens")
    assert flux.textos[0] == "a boat"
    assert flux.textos[1].startswith("a boat. delicate watercolor")
    assert client.get(f"/api/videos/{VID}").json()["materiais"]["imagens"][0]["desatualizado"] is False


def test_visual_padrao_nao_invalida_montagem_antiga(ambiente):
    """O resumo do que foi usado tem de ser o mesmo de antes de existirem estilos."""
    from app import producao

    servico, _, _ = ambiente
    video = servico.store.videos[VID]
    antes = producao.origem(video, "montagem", "9:16")
    cenas = [[1, "Um.", "", "", None, None]]
    assert antes == producao._resumo("9:16", "Jonas", video.apresentacao.model_dump(), cenas, [["Um.", None, None]])
    video.visual = Visual(imagem="ink")  # só a pintura: a montagem muda pelas imagens, não por isto
    assert producao.origem(video, "montagem", "9:16") == antes
    video.visual = Visual(cor_destaque="#000000")
    assert producao.origem(video, "montagem", "9:16") != antes


def test_criar_editar_e_apagar(ambiente, tmp_path):
    servico, _, client = ambiente
    criado = client.post("/api/estilos", json=ENTRADA)
    assert criado.status_code == 201
    eid = criado.json()["id"]
    assert client.post("/api/estilos", json=ENTRADA | {"nome": "meu ESTILO "}).status_code == 409
    client.post(f"/api/estilos/{eid}/aplicar", json={"videos": [VID]})

    def linha():
        return next(e for e in client.get("/api/estilos").json() if e["id"] == eid)

    assert (linha()["em_uso"], linha()["diferentes"]) == (1, [])
    assert client.put(f"/api/estilos/{eid}", json=ENTRADA | {"intervalo_blocos": 2}).status_code == 200
    assert linha()["diferentes"] == [VID]
    assert servico.store.videos[VID].apresentacao.intervalo_blocos == 0.5  # editar o modelo não mexe no vídeo
    assert Armazenamento(tmp_path / "estudio.db").estilos[eid].intervalo_blocos == 2

    assert client.delete(f"/api/estilos/{eid}").status_code == 204
    assert client.delete(f"/api/estilos/{eid}").status_code == 404
    assert Armazenamento(tmp_path / "estudio.db").estilos == {}
    assert client.get(f"/api/videos/{VID}").json()["visual"]["cor_destaque"] == "#112233"


def test_estilo_pronto_nao_muda(ambiente):
    _, _, client = ambiente
    assert client.put("/api/estilos/padrao", json=ENTRADA).status_code == 409
    assert client.delete("/api/estilos/padrao").status_code == 409
    assert PRONTOS[0].visual == Visual()


@pytest.mark.parametrize(
    "troca", [{"cor_texto": "red"}, {"fonte": "comic"}, {"fusao": 0}, {"legenda": 3}, {"musica_lufs": 0}]
)
def test_recusa_visual_que_quebraria_o_render(ambiente, troca):
    _, _, client = ambiente
    corpo = ENTRADA | {"visual": ENTRADA["visual"] | troca}
    assert client.post("/api/estilos", json=corpo).status_code == 422


def test_lote_com_video_inexistente_nao_muda_nenhum(ambiente):
    servico, _, client = ambiente
    r = client.post("/api/estilos/aquarela/aplicar", json={"videos": [VID, "nada/p1"]})
    assert r.status_code == 404
    assert servico.store.videos[VID].estilo_id is None


def test_parte_nova_herda_a_serie_e_aceita_outro_estilo(ambiente):
    servico, _, client = ambiente
    servico.aplicar_estilo("luz-dourada", [VID])
    servico.store.videos[VID].narrador_id = "voz-x"
    novo = {"serie": "jonas", "titulo": "Jonas 2"}
    client.post("/api/videos", json=novo | {"parte": 2})
    client.post("/api/videos", json=novo | {"parte": 3, "estilo_id": "padrao"})
    client.post("/api/videos", json=novo | {"parte": 1, "serie": "rute"})
    v = servico.store.videos
    assert (v["jonas/p2"].estilo_id, v["jonas/p2"].narrador_id) == ("luz-dourada", "voz-x")
    assert v["jonas/p3"].visual == Visual() and v["jonas/p3"].estilo_id == "padrao"
    assert v["rute/p1"].visual == Visual() and v["rute/p1"].estilo_id is None
    v["jonas/p2"].visual.cor_texto = "#000000"
    assert v[VID].visual.cor_texto != "#000000"  # cópia, não a mesma referência


def test_banco_da_versao_anterior_ganha_a_tabela(tmp_path):
    arquivo = tmp_path / "estudio.db"
    Armazenamento(arquivo).fechar()
    with sqlite3.connect(arquivo) as db:
        db.execute("DROP TABLE estilos")
    db.close()
    assert Armazenamento(arquivo).estilos == {}


def test_amostra_com_falha_explica_e_nao_fica_guardada(tmp_path):
    amostras = Amostras(tmp_path / "amostras", [sys.executable, "-c", "raise SystemExit('sem fonte')"])
    with pytest.raises(ErroAmostra, match="sem fonte"):
        amostras.fazer(Visual(), None)
    assert list((tmp_path / "amostras").iterdir()) == []
    assert amostras.quadro("../../x", 1) is None


def test_ponte_troca_so_o_pedido_no_render_de_verdade():
    """Roda a ponte contra o módulo real do pipeline: se ele mudar de nome ou tamanho, o teste acusa."""
    codigo = f"""
import sys, json, inspect
sys.path.insert(0, {str(PONTES)!r})
from estudio import render_jose as rj
import visual
fonte = inspect.getsource(rj.renderizar)
assert "tam_leg = 82 if vert else 58" in fonte, "o tamanho da legenda mudou no pipeline"
antes = (rj.GOLD, rj.WHITE, rj.XF, rj.MUSICA_LUFS)
padrao = json.loads({Visual().model_dump_json()!r})
visual.aplicar(rj, padrao)
assert (rj.GOLD, rj.WHITE, rj.XF, rj.MUSICA_LUFS) == antes, "o padrao do painel nao e o do pipeline"
assert rj.F("segoeuib.ttf", 82).size == 82 and rj.F("segoeuib.ttf", 48).size == 48
visual.aplicar(rj, padrao | dict(legenda=1.1, fonte="segoe", cor_destaque="#010203"))
assert rj.F("segoeuib.ttf", 82).size == 90 and rj.F("segoeuib.ttf", 48).size == 48
assert rj.GOLD == (1, 2, 3, 255) and "Segoe" in rj.F_gancho(84).getname()[0]
print("ok")
"""
    python = os.environ.get("ESTUDIO_PYTHON_PIPELINE") or sys.executable
    ambiente = {**os.environ, "PYTHONPATH": str(PASTA_PIPELINE), "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([python, "-c", codigo], capture_output=True, text=True, encoding="utf-8", env=ambiente)
    if "No module named" in r.stderr:
        pytest.skip("Python do pipeline sem cv2/PIL")
    assert r.stdout.strip() == "ok", r.stderr


def test_montagem_so_leva_visual_quando_foge_do_padrao(tmp_path):
    from app.montagem import Plano, escrever_pasta

    base = dict(serie={}, cenas={}, roteiro="", blocos=[], imagens={}, clipes={})
    escrever_pasta(Plano(**base), tmp_path / "a", 1)
    escrever_pasta(Plano(**base, visual={"fonte": "segoe"}), tmp_path / "b", 1)
    assert not (tmp_path / "a" / "visual.json").exists()
    assert json.loads((tmp_path / "b" / "visual.json").read_text(encoding="utf-8")) == {"fonte": "segoe"}
