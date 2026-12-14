"""Narração: Voice Studio travado (503/timeout) é reiniciado e a fala tentada de novo."""
import unittest
from unittest import mock

import requests

from estudio import narracao, servidor_voz


class Resp:
    def __init__(self, code, tipo="audio/wav"):
        self.status_code, self.headers, self.text, self.content = code, {"content-type": tipo}, "x", b"RIFF"


def narrador():
    n = narracao.Narrador.__new__(narracao.Narrador)
    n.ref = None
    return n


class Retomada(unittest.TestCase):
    def test_503_reinicia_e_passa(self):
        with mock.patch.object(requests, "post", side_effect=[Resp(503, "application/json"), Resp(200)]) as post, \
             mock.patch.object(servidor_voz, "reiniciar") as rein:
            r = narrador()._post_com_retomada({"text": "oi"})
        self.assertEqual(r.status_code, 200); self.assertEqual(post.call_count, 2); rein.assert_called_once()

    def test_timeout_reinicia(self):
        with mock.patch.object(requests, "post", side_effect=[requests.Timeout("t"), Resp(200)]), \
             mock.patch.object(servidor_voz, "reiniciar") as rein:
            narrador()._post_com_retomada({"text": "oi"})
        rein.assert_called_once()

    def test_desiste_depois_de_3(self):
        with mock.patch.object(requests, "post", return_value=Resp(503, "application/json")) as post, \
             mock.patch.object(servidor_voz, "reiniciar") as rein:
            with self.assertRaises(RuntimeError):
                narrador()._post_com_retomada({"text": "oi"})
        self.assertEqual(post.call_count, 3); self.assertEqual(rein.call_count, 2)

    def test_erro_400_nao_repete(self):
        with mock.patch.object(requests, "post", return_value=Resp(400, "application/json")) as post, \
             mock.patch.object(servidor_voz, "reiniciar") as rein:
            with self.assertRaises(RuntimeError):
                narrador()._post_com_retomada({"text": "oi"})
        self.assertEqual(post.call_count, 1); rein.assert_not_called()


class FimSuave(unittest.TestCase):
    def test_fim_seco_vira_descida(self):
        import os, tempfile, wave
        import numpy as np
        sr = 44100; t = np.arange(int(sr * 1.0)) / sr
        y = (0.3 * np.sin(2 * np.pi * 200 * t) * 32767).astype(np.int16)   # voz que para seco
        y = np.concatenate([y, np.zeros(int(sr * 0.2), np.int16)])
        arq = os.path.join(tempfile.mkdtemp(), "f.wav")
        with wave.open(arq, "wb") as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(y.tobytes())
        narracao.suavizar_fim(arq)
        with wave.open(arq) as wf:
            z = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(float)
        fim = int(sr * 1.0)
        nivel = lambda a, b: np.sqrt(np.mean(z[a:b] ** 2))
        self.assertLess(nivel(fim - 441, fim), nivel(0, 4410) * 0.05)        # últimos 10 ms quase mudos
        self.assertAlmostEqual(nivel(0, 4410), np.sqrt(np.mean(y[:4410].astype(float) ** 2)), delta=1)  # começo intacto


if __name__ == "__main__":
    unittest.main()
