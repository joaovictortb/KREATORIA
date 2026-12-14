"""Fase 1: tomadas, escolha, refazer um item, reabrir, montagem pelo pipeline e importação de séries."""

import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
import wave

import pytest
from fastapi.testclient import TestClient

from app import importacao, producao
from app.armazenamento import Armazenamento
from app.contexto import ContextoGeracao, Trabalho
from app.dominio import Apresentacao, Cena, EtapaRegistro, Video
from app.eventos import Barramento
from app.main import criar_app
from app.montagem import ErroMontagem, arquivo_palavras, distribuir, juntar_refs, planejar
from app.motor_demo import RECEITAS, MotorDemo
from app.motor_legenda import MotorWhisper, agrupar_palavras
from app.motor_narrador import MotorNarracao
from app.motor_video import MotorCapa, MotorMontagem
from app.pipeline import narradores
from app.processo import ErroProcesso, rodar
from app.servico import EstudioServico

VID = "jonas/p1"
URL = f"/api/videos/{VID}"
PYTHON_RENDER = os.environ.get("ESTUDIO_PYTHON_PIPELINE")


class MotorControlado:
    """O teste entrega cada arquivo na hora que quiser."""

    nome = "flux"

    def iniciar(self, contexto):
        self.ctx = contexto
        contexto.pasta_saida.mkdir(parents=True, exist_ok=True)

    def entregar(self, indice):
        t = self.ctx.lista()[indice]
        destino = self.ctx.destino(t, "cena", ".png")
        destino.write_bytes(b"\x89PNG")
        self.ctx.entregar(t, str(destino), {"semente": t.semente})


@pytest.fixture
def montar(tmp_path):
    def criar(motores):
        servico = EstudioServico(
            Armazenamento(tmp_path / "estudio.json"),
            Barramento(),
            motores=motores,
            gpu=lambda: None,
            voice_studio=lambda: False,
            pasta_audio=tmp_path / "audio",
        )
        return servico, TestClient(criar_app(servico))

    return criar


@pytest.fixture
def nas_imagens(montar):
    motor = MotorControlado()
    servico, client = montar({"flux": motor})
    client.post("/api/videos", json={"serie": "jonas", "parte": 1, "titulo": "Jonas"})
    client.put(f"{URL}/cenas", json=[{"n": i, "frase": f"frase {i}", "prompt": f"prompt {i}"} for i in (1, 2, 3)])
    for etapa in ("ideia", "roteiro", "cenas", "personagens"):
        servico.store.videos[VID].etapas[etapa] = EtapaRegistro(aprovada_em=1.0)
    return servico, client, motor


def gerar(client, etapa, **corpo):
    return client.post(f"{URL}/etapas/{etapa}/gerar", json=corpo or None)


def etapa(client, nome):
    return next(e for e in client.get(URL).json()["etapas"] if e["etapa"] == nome)


def material(client, nome, indice=0):
    return client.get(URL).json()["materiais"][nome][indice]


def test_imagem_aparece_assim_que_fica_pronta_e_sobrevive_ao_erro(nas_imagens):
    servico, client, motor = nas_imagens
    assert gerar(client, "imagens").status_code == 200
    motor.entregar(0)
    item = material(client, "imagens")
    assert len(item["tomadas"]) == 1
    assert client.get(f"/api/materiais/{item['escolhido']}").content == b"\x89PNG"
    assert client.get(URL).json()["gerando"]["imagens"][0]["faltam"] == [c.id for c in servico.store.videos[VID].cenas[1:]]

    motor.ctx.concluir("placa caiu", [])
    situacao = etapa(client, "imagens")
    assert situacao["status"] == "erro" and "1 de 3 já prontos" in situacao["motivo"]
    # "Repetir" só faz o que falta
    gerar(client, "imagens")
    assert [t.n for t in motor.ctx.trabalhos] == [2, 3]


def completar(client, motor, **corpo):
    assert gerar(client, "imagens", **corpo).status_code == 200
    for i in range(len(motor.ctx.trabalhos)):
        motor.entregar(i)
    motor.ctx.concluir(None, [])


def test_refazer_uma_cena_com_variacoes_e_escolher(nas_imagens):
    _, client, motor = nas_imagens
    completar(client, motor)
    cena2 = material(client, "imagens", 1)
    primeira = cena2["escolhido"]

    completar(client, motor, itens=[cena2["alvo"]], variacoes=3)
    sementes = [t.semente for t in motor.ctx.trabalhos]
    assert len(set(sementes)) == 3 and 7002 not in sementes  # nenhuma repete a primeira
    cena2 = material(client, "imagens", 1)
    assert len(cena2["tomadas"]) == 4 and cena2["escolhido"] == cena2["tomadas"][0]["id"] != primeira
    assert len(material(client, "imagens", 0)["tomadas"]) == 1

    corpo = {"alvo": cena2["alvo"], "material_id": primeira}
    assert client.post(f"{URL}/etapas/imagens/escolher", json=corpo).status_code == 200
    assert material(client, "imagens", 1)["escolhido"] == primeira
    outra = material(client, "imagens", 0)["escolhido"]
    assert client.post(f"{URL}/etapas/imagens/escolher", json={**corpo, "material_id": outra}).status_code == 404
    assert gerar(client, "imagens", itens=["nao-existe"]).status_code == 400


def test_falha_ao_refazer_nao_impede_aprovar_o_que_ja_existe(nas_imagens):
    _, client, motor = nas_imagens
    completar(client, motor)
    gerar(client, "imagens", itens=[material(client, "imagens")["alvo"]])
    motor.ctx.concluir("placa caiu", [])
    situacao = etapa(client, "imagens")
    assert situacao["status"] == "aguardando_aprovacao" and "placa caiu" in situacao["motivo"]
    assert client.post(f"{URL}/etapas/imagens/aprovar").status_code == 200


def test_remover_cena_nao_troca_a_imagem_das_outras(nas_imagens):
    _, client, motor = nas_imagens
    completar(client, motor)
    cenas = client.get(URL).json()["cenas"]
    da_tres = material(client, "imagens", 2)["escolhido"]
    client.put(f"{URL}/cenas", json=[{**cenas[0]}, {**cenas[2], "n": 2}])
    segunda = material(client, "imagens", 1)
    assert segunda["n"] == 2 and segunda["escolhido"] == da_tres and not segunda["desatualizado"]


def test_imagem_de_prompt_antigo_e_avisada_mas_aceita(nas_imagens):
    _, client, motor = nas_imagens
    completar(client, motor)
    cenas = client.get(URL).json()["cenas"]
    cenas[0]["prompt"] = "outro prompt"
    client.put(f"{URL}/cenas", json=cenas)
    assert material(client, "imagens")["desatualizado"]
    assert etapa(client, "imagens")["status"] == "aguardando_aprovacao"


def test_reabrir_devolve_a_etapa_e_guarda_o_material(nas_imagens):
    servico, client, motor = nas_imagens
    completar(client, motor)
    client.post(f"{URL}/etapas/imagens/aprovar")
    client.post(f"{URL}/etapas/animacao/pular")
    assert "Reabra" in gerar(client, "imagens").json()["detail"]
    corpo = {"alvo": material(client, "imagens")["alvo"], "material_id": material(client, "imagens")["escolhido"]}
    assert client.post(f"{URL}/etapas/imagens/escolher", json=corpo).status_code == 409

    assert client.post(f"{URL}/etapas/imagens/reabrir").status_code == 200
    assert etapa(client, "imagens")["status"] == "aguardando_aprovacao"
    assert etapa(client, "animacao")["status"] == "pulada"  # decisão de pular não se perde
    assert client.post(f"{URL}/etapas/imagens/reabrir").status_code == 409


def test_dados_antigos_ganham_tomadas(nas_imagens, tmp_path):
    servico, client, motor = nas_imagens
    completar(client, motor)
    caminho = tmp_path / "antigo.json"
    dados = {
        "schema": 1,
        "videos": {k: v.model_dump(mode="json") for k, v in servico.store.videos.items()},
        "geracoes": {k: g.model_dump(mode="json") for k, g in servico.store.geracoes.items()},
    }
    video, (geracao,) = dados["videos"][VID], dados["geracoes"].values()
    geracao["arquivos"] = [m["caminho"] for m in video.pop("materiais")]
    for campo in ("escolhas", "apresentacao"):
        video.pop(campo)
    for cena in video["cenas"]:
        cena.pop("id")
    geracao.pop("alvos")
    caminho.write_text(json.dumps(dados), encoding="utf-8")

    store = Armazenamento(caminho)
    assert producao.pendentes(store.videos[VID], "imagens") == [] and len(store.videos[VID].materiais) == 3
    store.salvar()
    assert len(Armazenamento(caminho).videos[VID].materiais) == 3  # não duplica na segunda vez


def video_texto(blocos, frases):
    cenas = [Cena(id=f"c{i}", n=i, frase=f, prompt="x") for i, f in enumerate(frases, 1)]
    return Video(id=VID, serie="jonas", parte=1, titulo="Jonas", criado_em=1, blocos=blocos, cenas=cenas)


def test_audio_acompanha_o_texto_quando_um_bloco_entra_antes():
    from app.dominio import Material

    v = video_texto(["um"], [])
    origem = producao.origem(v, "narracao", "1")
    v.materiais.append(Material(id="a", etapa="narracao", alvo="1", caminho="a.wav", criado_em=1, origem=origem))
    assert producao.pendentes(v, "narracao") == []
    v.blocos = ["novo", "um"]
    assert producao.pendentes(v, "narracao") == ["1"]
    assert producao.escolhido(v, "narracao", "2").id == "a"


def test_frases_das_cenas_encaixam_nos_blocos():
    v = video_texto(["Veio a palavra, — Jonas. Ele fugiu!", "Fim."], ["veio a palavra Jonas", "Ele fugiu", "Fim"])
    trechos = [[(c.n, t) for c, t in b] for b in distribuir(v.blocos, v.cenas)]
    assert trechos == [[(1, "Veio a palavra, — Jonas."), (2, "Ele fugiu!")], [(3, "Fim.")]]
    assert " ".join(t for _, t in trechos[0]) == v.blocos[0]  # nenhuma palavra se perde


@pytest.mark.parametrize(
    ("blocos", "frases", "mensagem"),
    [
        (["Um dois três."], ["Um dois"], "Falta cena"),
        (["Um dois."], ["Um três"], "cena 1 não bate"),
        (["Um."], ["Um", "sobrou"], "cena 2"),
        (["Um.", "Dois."], ["Um dois"], "cena 1 não bate"),
    ],
)
def test_frase_que_nao_bate_e_explicada(blocos, frases, mensagem):
    v = video_texto(blocos, frases)
    with pytest.raises(ErroMontagem, match=mensagem):
        distribuir(v.blocos, v.cenas)


def test_referencias_do_bloco():
    assert juntar_refs(["Gn 12:1-2", "Gn 12:4"]) == "Gn 12:1-4"
    assert juntar_refs(["Gn 12:1", "Gn 15:2"]) == "Gn 12:1"
    assert juntar_refs([]) == ""


def test_grupos_de_legenda_iguais_aos_do_render():
    ws = [{"w": w, "t": float(i), "d": 1.0} for i, w in enumerate("Veio a palavra do Senhor. Jonas, porém, fugiu".split())]
    assert [g["texto"] for g in agrupar_palavras(ws)] == ["Veio a palavra", "do Senhor.", "Jonas, porém,", "fugiu"]


def tom(destino, segundos=2.0):
    destino.parent.mkdir(parents=True, exist_ok=True)
    total = int(16000 * segundos)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"".join(struct.pack("<h", int(6000 * math.sin(i / 12))) for i in range(total)))


def contexto(tmp_path, trabalhos, **extra):
    fim, entregues = [], []
    ctx = ContextoGeracao(
        textos=[],
        narrador_id=extra.pop("narrador_id", None),
        pasta_saida=tmp_path / "saida",
        progresso=lambda pct: None,
        concluir=lambda erro, arquivos: fim.append((erro, arquivos)),
        cancelado=extra.pop("cancelado", lambda: False),
        trabalhos=trabalhos,
        entregar=lambda t, arquivo, meta: entregues.append((t.alvo, arquivo, meta)),
        **extra,
    )
    return ctx, fim, entregues


def test_legenda_mostra_o_texto_do_roteiro_com_o_tempo_ouvido(tmp_path):
    wav = tmp_path / "a.wav"
    tom(wav, 3)

    class Ouvido:
        def transcrever(self, caminho):
            ouvidas = [("veio", 0.1, 0.4), ("a", 0.5, 0.6), ("palavra", 0.7, 1.2)]
            return [{"inicio": 0.1, "fim": 1.2, "texto": "veio a palavra", "palavras": ouvidas}]

    ctx, fim, entregues = contexto(tmp_path, [Trabalho("1", 1, "Veio a PALAVRA.", entrada=str(wav))])
    MotorWhisper(Ouvido).executar(ctx)
    assert fim[0][0] is None, fim
    srt = tmp_path / "saida" / "bloco01.srt"
    assert "Veio a PALAVRA." in srt.read_text(encoding="utf-8")
    palavras = json.loads(arquivo_palavras(srt).read_text(encoding="utf-8"))
    assert [p["t"] for p in palavras] == [0.1, 0.5, 0.7]
    assert entregues[0][2]["revisao"]["graves"] == []


def test_narracao_do_pipeline_entrega_bloco_a_bloco(tmp_path):
    ponte = tmp_path / "ponte.py"
    ponte.write_text(
        "import json, shutil, sys\n"
        "p = json.load(open(sys.argv[1], encoding='utf-8'))\n"
        "print('[gpu] aviso qualquer')\n"
        f"fonte = {str(tmp_path / 'fonte.wav')!r}\n"
        "for i in p['itens']:\n"
        "    shutil.copy(fonte, i['saida'])\n"
        "    if i['texto'] == 'falha': sys.exit('a voz falhou')\n"
        "    ws = [{'w': w, 't': 0.1, 'd': 0.1} for w in i['texto'].split()]\n"
        "    print('PRONTO ' + json.dumps({'indice': i['indice'], 'nota': 0.95, 'palavras': ws}), flush=True)\n",
        encoding="utf-8",
    )
    tom(tmp_path / "fonte.wav")
    trabalhos = [Trabalho("1", 1, "olá você"), Trabalho("2", 2, "falha")]
    ctx, fim, entregues = contexto(
        tmp_path, trabalhos, narrador_id="voz_x.json", video=video_texto(["olá você", "falha"], [])
    )
    MotorNarracao(studio=None, comando=[sys.executable, str(ponte)]).executar(ctx)
    assert "a voz falhou" in fim[0][0]
    ((alvo, arquivo, meta),) = entregues  # o primeiro bloco não se perde com a falha do segundo
    assert alvo == "1" and meta["conferencia"] == 0.95 and meta["revisao"]["duracao"] == 2.0
    assert arquivo_palavras(tmp_path / "saida" / "bloco01.wav").is_file() and arquivo.endswith("bloco01.wav")


def test_subprocesso_obedece_cancelamento_e_silencio(tmp_path):
    dormir = [sys.executable, "-c", "import time; time.sleep(60)"]
    inicio = time.time()
    ctx, *_ = contexto(tmp_path, [], cancelado=lambda: time.time() - inicio > 1)
    assert rodar(dormir, ctx, cwd=tmp_path) is False
    ctx, *_ = contexto(tmp_path, [])
    with pytest.raises(ErroProcesso, match="Sem resposta"):
        rodar(dormir, ctx, cwd=tmp_path, silencio_max_s=1.0)
    assert time.time() - inicio < 30


def test_demonstracao_vai_do_roteiro_a_capa(montar, tmp_path, monkeypatch):
    if shutil.which("ffmpeg") is None:
        pytest.skip("sem ffmpeg")
    tom(tmp_path / "musica.wav")
    monkeypatch.setattr("app.montagem.MUSICA", tmp_path / "musica.wav")
    motores = {n: MotorDemo(n, espera_s=0) for n in RECEITAS} | {"capa": MotorCapa()}
    servico, client = montar(motores)
    client.post("/api/videos", json={"serie": "jonas", "parte": 1, "titulo": "Jonas"})
    client.patch(URL, json={"blocos": ["Veio a palavra. Jonas fugiu."], "apresentacao": {"gancho": "E se FOSSE você?"}})
    cenas = [{"n": 1, "frase": "Veio a palavra.", "prompt": "a", "movimento": "wind"}]
    client.put(f"{URL}/cenas", json=cenas)
    assert "Falta cena" in client.get(URL).json()["conferencia_frases"]
    client.put(f"{URL}/cenas", json=[*cenas, {"n": 2, "frase": "Jonas fugiu.", "prompt": "b"}])
    assert client.get(URL).json()["conferencia_frases"] is None
    assert client.get(URL).json()["apresentacao"]["comenta"] == "AMÉM"  # o que não foi enviado fica

    for nome in ("ideia", "roteiro", "cenas", "personagens"):
        assert client.post(f"{URL}/etapas/{nome}/aprovar").status_code == 200
    for nome in ("imagens", "animacao", "narracao", "legendas", "montagem", "capa"):
        r = gerar(client, nome)
        assert r.status_code == 200 and r.json()["status"] != "erro", (nome, r.text)
        limite = time.time() + 30
        while servico.geracoes(ativas=True) and time.time() < limite:
            time.sleep(0.02)
        assert etapa(client, nome)["status"] == "aguardando_aprovacao", (nome, etapa(client, nome))
        assert client.post(f"{URL}/etapas/{nome}/aprovar").status_code == 200
    capas = material(client, "capa")["tomadas"]
    assert len(capas) == 4 and capas[0]["meta"]["segundo"] == 0

    # trocar a narração depois invalida só o que depende dela
    client.post(f"{URL}/etapas/narracao/reabrir")
    client.patch(URL, json={"blocos": ["Veio a palavra. Jonas fugiu!"]})
    video = servico.store.videos[VID]
    assert producao.pendentes(video, "imagens") == [] and producao.pendentes(video, "narracao") == ["1"]


def python_do_render():
    candidatos = [PYTHON_RENDER, sys.executable, os.path.join(sys.base_prefix, "python.exe")]
    for python in filter(None, candidatos):
        teste = [python, "-c", "import cv2, numpy, PIL"]
        if os.path.exists(python) and subprocess.run(teste, capture_output=True, check=False).returncode == 0:
            return python
    return None


@pytest.mark.skipif(os.name != "nt" or shutil.which("ffmpeg") is None, reason="o render usa fontes do Windows e ffmpeg")
def test_montagem_real_com_o_render_do_pipeline(tmp_path, monkeypatch):
    python = python_do_render()
    if python is None:
        pytest.skip("nenhum Python com cv2, numpy e Pillow")
    from app.dominio import Material
    from app.motor_demo import _imagem, _voz
    from app.motor_legenda import gravar_legenda

    tom(tmp_path / "musica.wav", 5)
    monkeypatch.setattr("app.montagem.MUSICA", tmp_path / "musica.wav")
    v = video_texto(["Veio a palavra. Jonas fugiu."], ["Veio a palavra.", "Jonas fugiu."])
    v.apresentacao = Apresentacao(gancho="E se FOSSE você?", total_partes=2)

    def guardar(etapa, alvo, arquivo):
        v.materiais.append(Material(id=etapa + alvo, etapa=etapa, alvo=alvo, caminho=arquivo.name, criado_em=1))

    for c in v.cenas:
        arquivo = tmp_path / f"{c.id}.png"
        _imagem(arquivo, Trabalho(c.id, c.n, semente=c.n))
        guardar("imagens", c.id, arquivo)
    _voz(tmp_path / "b.wav", Trabalho("1", 1, v.blocos[0]))
    guardar("narracao", "1", tmp_path / "b.wav")
    with pytest.raises(ErroMontagem, match="tempo das palavras do bloco 1"):
        planejar(v, tmp_path)
    palavras = json.loads(arquivo_palavras(tmp_path / "b.wav").read_text(encoding="utf-8"))
    guardar("legendas", "1", gravar_legenda(tmp_path / "b.srt", palavras))

    ctx, fim, entregues = contexto(tmp_path, [Trabalho("9:16", 1)], video=v, base=tmp_path)
    ponte = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pontes", "montar.py")
    MotorMontagem([python, ponte]).executar(ctx)
    assert fim[0][0] is None, fim
    ((_, arquivo, meta),) = entregues
    assert os.path.getsize(arquivo) > 10_000 and 5 < meta["duracao"] < 12
    assert not any("resolução" in p or "sem áudio" in p or "duração" in p for p in meta["problemas"])
    assert not (tmp_path / "saida" / "obra").exists()


def test_narradores_do_pipeline_sem_caminho_de_fora():
    ids = [n["id"] for n in narradores()]
    assert "voz_narrador_senhor.json" in ids and "narradores/irma-lucia.json" in ids


def test_voz_so_da_lista(montar):
    _, client = montar({})
    client.post("/api/videos", json={"serie": "jonas", "parte": 1, "titulo": "Jonas"})
    assert client.patch(URL, json={"narrador_id": "../serie.json"}).status_code == 400
    assert client.patch(URL, json={"narrador_id": "voz_narrador_senhor.json"}).status_code == 200
    assert client.patch(URL, json={"narrador_id": ""}).json()["narrador_id"] == ""


def serie_falsa(raiz, publicado=False):
    pasta = raiz / "jonas"
    (pasta / "roteiro").mkdir(parents=True)
    (pasta / "p1" / "img").mkdir(parents=True)
    serie = {"slug": "jonas", "titulo": "Jonas", "livro": "Jonas", "abrev": "Jn", "total": 2, "voz": "v.json"}
    serie |= {"musica": "nada.mp3", "credito_musica": "", "ritmo": {"gap": 1.2, "velocidade": 0.9}, "camera": "pan"}
    (pasta / "serie.json").write_text(json.dumps(serie), encoding="utf-8")
    linhas = "| nº | frase | ref | desc | pers |\n|---|---|---|---|---|\n"
    linhas += "| 1 | Veio a palavra. | Jn 1:1 | d | p |\n| 2 | Jonas fugiu. | Jn 1:3 | d | p |\n"
    (pasta / "roteiro" / "parte1.md").write_text(linhas, encoding="utf-8")
    cenas = {"1": {"prompt": "a"}, "2": {"prompt": "b", "anima": "waves"}}
    cfg = {"cenas": cenas, "gancho": "E se?", "blocos": [{"cenas": [2], "titulo": "Fuga"}, {"cenas": [1]}]}
    (pasta / "cenas_p1.json").write_text(json.dumps(cfg), encoding="utf-8")
    (pasta / "p1" / "img" / "cena02_v.png").write_bytes(b"dois")
    tom(pasta / "p1" / "voz" / "bloco01.wav")
    palavras = [{"w": w, "t": 0.1, "d": 0.2} for w in ("Jonas", "fugiu.")]
    tempos = [{"b": 1, "texto": "Jonas fugiu.", "palavras": palavras}]
    (pasta / "p1" / "tempos_blocos.json").write_text(json.dumps(tempos), encoding="utf-8")
    if publicado:
        (pasta / "p1" / "publicado.json").write_text("{}", encoding="utf-8")


def test_importa_serie_na_ordem_da_narracao(tmp_path):
    raiz = tmp_path / "pipeline"
    serie_falsa(raiz)
    assert importacao.listar(set(), raiz)[0]["partes"] == [1]
    base = tmp_path / "audio"
    video, avisos = importacao.importar("jonas", 1, base, 100.0, raiz)
    assert avisos == []
    assert [c.frase for c in video.cenas] == ["Jonas fugiu.", "Veio a palavra."] and video.cenas[0].titulo == "Fuga"
    assert video.apresentacao.velocidade == 0.9 and video.apresentacao.total_partes == 2
    assert distribuir(video.blocos, video.cenas)
    # a cena 2 do pipeline virou a 1ª daqui, com a imagem dela
    imagem = producao.escolhido(video, "imagens", video.cenas[0].id)
    assert (base / imagem.caminho).read_bytes() == b"dois"
    assert producao.pendentes(video, "narracao") == ["2"] and producao.pendentes(video, "legendas") == ["2"]
    assert "imagens" not in video.etapas


def test_importar_pela_api_nao_toca_em_video_existente(montar, tmp_path, monkeypatch):
    raiz = tmp_path / "pipeline"
    serie_falsa(raiz, publicado=True)
    monkeypatch.setattr(importacao.listar, "__defaults__", (raiz,))
    monkeypatch.setattr(importacao.importar, "__defaults__", (raiz,))
    _, client = montar({})
    r = client.post("/api/importacao", json={"serie": "jonas"}).json()
    assert r == {"importados": [VID], "avisos": []}
    assert client.get(URL).json()["status_atual"] == "concluido"
    client.patch(URL, json={"titulo": "Meu título"})
    assert client.post("/api/importacao", json={"serie": "jonas"}).json()["importados"] == []
    assert client.get(URL).json()["titulo"] == "Meu título"
    assert client.get("/api/importacao").json()[0]["importadas"] == [1]
    assert client.post("/api/importacao", json={"serie": "nao-existe"}).status_code == 404
