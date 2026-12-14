import time
from pathlib import Path

import pytest

from app.motor_legenda import MODELO_PADRAO, MotorWhisper, formatar_tempo_srt, gerar_srt
from app.motor_voz import ContextoGeracao


def test_formatar_tempo_srt():
    assert formatar_tempo_srt(0) == "00:00:00,000"
    assert formatar_tempo_srt(3661.5) == "01:01:01,500"
    assert formatar_tempo_srt(0.0019) == "00:00:00,002"


def test_gerar_srt_numera_e_ignora_segmento_vazio():
    srt = gerar_srt(
        [
            {"inicio": 0.0, "fim": 1.2, "texto": "Deus fez uma promessa"},
            {"inicio": 1.2, "fim": 2.0, "texto": "   "},
            {"inicio": 2.0, "fim": 3.5, "texto": "a Abraão."},
        ]
    )
    assert srt == (
        "1\n00:00:00,000 --> 00:00:01,200\nDeus fez uma promessa\n\n2\n00:00:02,000 --> 00:00:03,500\na Abraão.\n"
    )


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


class TranscritorFalso:
    def __init__(self, falha=None):
        self.chamadas = []
        self._falha = falha

    def transcrever(self, caminho):
        self.chamadas.append(caminho)
        if self._falha:
            raise self._falha
        return [{"inicio": 0.0, "fim": 1.0, "texto": f"texto de {Path(caminho).name}"}]


def contexto(tmp_path: Path, entradas, grav: Gravacao) -> ContextoGeracao:
    return ContextoGeracao(
        textos=[],
        narrador_id=None,
        pasta_saida=tmp_path / "legendas",
        progresso=grav.progresso,
        concluir=grav.concluir,
        cancelado=grav.cancelado,
        entradas=entradas,
    )


def test_gera_srt_e_json_por_entrada(tmp_path):
    fake = TranscritorFalso()
    grav = Gravacao()
    MotorWhisper(lambda: fake).executar(contexto(tmp_path, ["/x/bloco01.wav", "/x/bloco02.wav"], grav))

    assert grav.concluido[0] is None
    assert [Path(a).name for a in grav.concluido[1]] == ["bloco01.srt", "bloco02.srt"]
    assert (tmp_path / "legendas" / "bloco02.json").exists()
    assert "texto de bloco02.wav" in (tmp_path / "legendas" / "bloco02.srt").read_text(encoding="utf-8")
    assert grav.progressos == [0.0, 50.0]


def test_sem_entrada_vira_erro(tmp_path):
    grav = Gravacao()
    MotorWhisper(lambda: TranscritorFalso()).executar(contexto(tmp_path, [], grav))
    assert grav.concluido == ("Nenhum áudio de entrada para legendar", [])


def test_falha_do_transcritor_vira_erro_da_geracao(tmp_path):
    grav = Gravacao()
    MotorWhisper(lambda: TranscritorFalso(RuntimeError("modelo ausente"))).executar(
        contexto(tmp_path, ["/x/bloco01.wav"], grav)
    )
    assert grav.concluido == ("modelo ausente", [])


def test_cancelamento_interrompe_antes_de_transcrever(tmp_path):
    fake = TranscritorFalso()
    grav = Gravacao(cancelar=True)
    MotorWhisper(lambda: fake).executar(contexto(tmp_path, ["/x/bloco01.wav"], grav))
    assert fake.chamadas == []
    assert grav.concluido is None


def test_iniciar_roda_em_thread(tmp_path):
    grav = Gravacao()
    MotorWhisper(lambda: TranscritorFalso()).iniciar(contexto(tmp_path, ["/x/bloco01.wav"], grav))
    for _ in range(100):
        if grav.concluido is not None:
            break
        time.sleep(0.02)
    assert grav.concluido[0] is None


@pytest.mark.skipif(not MODELO_PADRAO.is_dir(), reason="modelo faster-whisper base não encontrado")
def test_integracao_transcreve_wav_real(tmp_path):
    wav = Path("D:/tmp/api_teste/bloco01_via_api.wav")
    if not wav.exists():
        pytest.skip("WAV de narração real não disponível")
    grav = Gravacao()
    MotorWhisper().executar(contexto(tmp_path, [str(wav)], grav))
    assert grav.concluido[0] is None
    texto = (tmp_path / "legendas" / "bloco01.srt").read_text(encoding="utf-8").lower()
    assert "abra" in texto or "deus" in texto
