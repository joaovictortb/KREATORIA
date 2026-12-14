from pathlib import Path

import httpx

from app.motor_voz import ContextoGeracao, MotorVoxCPM2

WAV = b"RIFF" + b"\x00" * 40


class Gravacao:
    """Coleta o que o motor reportou via callbacks."""

    def __init__(self, cancelar_apos: int | None = None) -> None:
        self.progressos: list[float] = []
        self.concluido: tuple[str | None, list[str]] | None = None
        self._cancelar_apos = cancelar_apos
        self._chamadas = 0

    def progresso(self, pct: float) -> None:
        self.progressos.append(pct)

    def concluir(self, erro, arquivos) -> None:
        self.concluido = (erro, arquivos)

    def cancelado(self) -> bool:
        self._chamadas += 1
        return self._cancelar_apos is not None and self._chamadas > self._cancelar_apos


def contexto(tmp_path: Path, textos, gravacao: Gravacao, narrador="perfil-x") -> ContextoGeracao:
    return ContextoGeracao(
        textos=textos,
        narrador_id=narrador,
        pasta_saida=tmp_path / "saida",
        progresso=gravacao.progresso,
        concluir=gravacao.concluir,
        cancelado=gravacao.cancelado,
    )


def motor_com(handler) -> MotorVoxCPM2:
    cliente = httpx.Client(base_url="http://voz.test", transport=httpx.MockTransport(handler), timeout=5)
    return MotorVoxCPM2(cliente=cliente, espera_retentativa_s=0)


def test_gera_um_wav_por_bloco_com_engine_e_narrador(tmp_path):
    enviados = []

    def handler(req: httpx.Request) -> httpx.Response:
        assert req.url.path == "/generate"
        enviados.append(dict(x.split("=", 1) for x in req.content.decode().split("&")))
        return httpx.Response(200, content=WAV, headers={"content-type": "audio/wav"})

    g = Gravacao()
    motor_com(handler).executar(contexto(tmp_path, ["um", "dois"], g))

    assert g.concluido[0] is None
    assert [Path(a).name for a in g.concluido[1]] == ["bloco01.wav", "bloco02.wav"]
    assert all(Path(a).read_bytes() == WAV for a in g.concluido[1])
    assert g.progressos == [0.0, 50.0]
    assert all(e["engine"] == "voxcpm2" for e in enviados)
    assert all(e["profile_id"] == "perfil-x" for e in enviados)


def test_erro_http_vira_erro_da_geracao_com_detalhe(tmp_path):
    def handler(req):
        return httpx.Response(500, json={"detail": "modelo corrompido"})

    g = Gravacao()
    motor_com(handler).executar(contexto(tmp_path, ["um"], g))
    assert g.concluido == ("Voice Studio respondeu 500: modelo corrompido", [])


def test_voice_studio_fora_do_ar_tem_mensagem_clara(tmp_path):
    def handler(req):
        raise httpx.ConnectError("recusada", request=req)

    g = Gravacao()
    motor_com(handler).executar(contexto(tmp_path, ["um"], g))
    assert g.concluido[0].startswith("Voice Studio fora do ar")


def test_503_faz_uma_retentativa(tmp_path):
    chamadas = []

    def handler(req):
        chamadas.append(1)
        return (
            httpx.Response(503, json={"detail": "carregando"})
            if len(chamadas) == 1
            else httpx.Response(200, content=WAV)
        )

    g = Gravacao()
    motor_com(handler).executar(contexto(tmp_path, ["um"], g))
    assert len(chamadas) == 2
    assert g.concluido[0] is None


def test_corpo_que_nao_e_wav_e_erro(tmp_path):
    def handler(req):
        return httpx.Response(200, content=b"<html>oops</html>")

    g = Gravacao()
    motor_com(handler).executar(contexto(tmp_path, ["um"], g))
    assert "não é um WAV" in g.concluido[0]


def test_cancelamento_para_entre_blocos(tmp_path):
    chamadas = []

    def handler(req):
        chamadas.append(1)
        return httpx.Response(200, content=WAV)

    g = Gravacao(cancelar_apos=1)
    motor_com(handler).executar(contexto(tmp_path, ["um", "dois", "tres"], g))
    assert len(chamadas) == 1
    assert g.concluido is None  # cancelado: não reporta conclusão


def test_iniciar_roda_em_thread_sem_bloquear(tmp_path):
    def handler(req):
        return httpx.Response(200, content=WAV)

    g = Gravacao()
    motor = motor_com(handler)
    motor.iniciar(contexto(tmp_path, ["um"], g))
    import time

    for _ in range(100):
        if g.concluido is not None:
            break
        time.sleep(0.02)
    assert g.concluido == (None, [str(tmp_path / "saida" / "bloco01.wav")])
