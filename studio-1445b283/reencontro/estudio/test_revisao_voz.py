"""Testes da revisão das narrações: python -m unittest estudio.test_revisao_voz (dentro de reencontro/)."""
import unittest

import numpy as np

from . import revisao_voz as rv

SR = rv.SR


def voz(segundos, f0=110.0, subida_st=0.0, vibrato=4.0):
    """Sinal com cara de voz: harmônicos, altura variando (vibrato de entonação) e subida opcional no fim."""
    t = np.arange(int(segundos * SR)) / SR
    st = vibrato * np.sin(2 * np.pi * 0.7 * t) + subida_st * np.clip((t - (segundos - 0.4)) / 0.4, 0, 1)
    f = f0 * 2 ** (st / 12)
    fase = 2 * np.pi * np.cumsum(f) / SR
    return 0.3 * (np.sin(fase) + 0.5 * np.sin(2 * fase) + 0.25 * np.sin(3 * fase))


def com_silencio(y, antes=0.1, depois=0.3):
    return np.concatenate([np.zeros(int(antes * SR)), y, np.zeros(int(depois * SR))]).astype(np.float32)


class Pontas(unittest.TestCase):
    def test_decaimento_natural_passa(self):
        y = voz(1.5)
        y[-int(0.3 * SR):] *= np.linspace(1, 0.001, int(0.3 * SR)) ** 2
        p = rv.medir_pontas(com_silencio(y))
        self.assertLess(p["saida_rel_db"], rv.SAIDA_RAPIDA)

    def test_corte_seco_reprova(self):
        p = rv.medir_pontas(com_silencio(voz(1.5)))
        self.assertGreater(p["saida_rel_db"], rv.SAIDA_CORTADA)
        f = {"pontas": p, "entonacao": {}, "emocao": "neutra"}
        graves, _ = rv.avaliar(f, {})
        self.assertTrue(any("cortada no fim" in g for g in graves))


class Entonacao(unittest.TestCase):
    def test_monotona_e_viva(self):
        mono = rv.medir_entonacao(rv.contorno_f0(com_silencio(voz(2.0, vibrato=0.2))))
        viva = rv.medir_entonacao(rv.contorno_f0(com_silencio(voz(2.0, vibrato=5.0))))
        self.assertLess(mono["variacao_st"], rv.MONOTONA_ST)
        self.assertGreater(viva["variacao_st"], rv.MONOTONA_ST)

    def test_pergunta_sobe(self):
        e = rv.medir_entonacao(rv.contorno_f0(com_silencio(voz(2.0, vibrato=0.3, subida_st=4.0))))
        self.assertGreater(e["final_st"], 0.8)


class Texto(unittest.TestCase):
    def test_ultima_palavra(self):
        ouvidas = [("Ele", 0, .2), ("foi", .2, .4), ("para", .4, .6), ("casa.", .6, .9)]
        self.assertTrue(rv.comparar_texto("Ele foi para casa.", ouvidas)["ultima_ok"])
        r = rv.comparar_texto("Ele foi para casa do pai.", ouvidas)
        self.assertFalse(r["ultima_ok"])
        self.assertEqual(r["ultima_palavra"], "pai")

    def test_emocao(self):
        self.assertEqual(rv.emocao_esperada("Você já esperou alguém voltar para casa?"), "pergunta")
        self.assertEqual(rv.emocao_esperada("Vamos fazer festa!"), "forte")
        self.assertEqual(rv.emocao_esperada("Ele passou fome e chorou."), "triste")
        self.assertEqual(rv.emocao_esperada("O pai o abraçou com alegria."), "alegre")


if __name__ == "__main__":
    unittest.main()
