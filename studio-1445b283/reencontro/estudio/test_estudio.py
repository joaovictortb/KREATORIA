"""Testes do fluxo (sem GPU). Rodar: python -m unittest estudio.test_estudio  (na pasta reencontro/)."""
import json, os, shutil, subprocess, tempfile, unittest

from . import montagem, qualidade
from .serie import Serie


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


class SerieFalsa(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.dir, "roteiro"))
        json.dump({"slug": "teste", "titulo": "Série Teste", "livro": "Êxodo", "abrev": "Êx", "total": 2,
                   "voz": "x.json", "musica": "m.mp3", "credito_musica": "c"},
                  open(os.path.join(self.dir, "serie.json"), "w", encoding="utf-8"))
        open(os.path.join(self.dir, "roteiro", "parte1.md"), "w", encoding="utf-8").write(
            "| nº | frase | ref | desc | pers |\n|---|---|---|---|---|\n"
            "| 1 | Moisés estendeu a mão. | Êx 14:21 | d | Moisés |\n"
            "| 2 | O povo passou. | Êx 14:22 | d | povo |\n")
        json.dump({"cenas": {"1": {"prompt": "a", "ip": 0}, "2": {"prompt": "b", "ip": 0, "anima": "x"}}},
                  open(os.path.join(self.dir, "cenas_p1.json"), "w", encoding="utf-8"))
        self.s = Serie.abrir(self.dir)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_roteiro_e_referencias(self):
        self.assertEqual([c["n"] for c in self.s.roteiro(1)], [1, 2])
        self.assertEqual(self.s.faixa(1), "Êxodo 14:21-22")
        self.assertEqual(self.s.ref_extenso("Êx 14:21"), "Êxodo 14:21")
        self.assertIn("Continua na parte 2", self.s.cartao_linhas(1))
        self.assertIn("Continua na parte 2", self.s.cartao_fala(1))

    def test_gancho_e_comenta(self):
        self.assertEqual(self.s.gancho(1), "")          # sem gancho: título normal do bloco 1
        self.assertEqual(self.s.comenta(1), "AMÉM")     # padrão da placa final
        cfg = json.load(open(os.path.join(self.dir, "cenas_p1.json"), encoding="utf-8"))
        cfg.update(gancho=" E se o mar NÃO abrisse? ", comenta="")
        json.dump(cfg, open(os.path.join(self.dir, "cenas_p1.json"), "w", encoding="utf-8"))
        self.assertEqual(self.s.gancho(1), "E se o mar NÃO abrisse?")
        self.assertEqual(self.s.comenta(1), "")

    def test_destaque_so_na_palavra_em_maiuscula(self):
        from .render_jose import destaques
        self.assertEqual(destaques("E se Deus te pedisse para ir embora AGORA?"),
                         [("E", False), ("se", False), ("Deus", False), ("te", False), ("pedisse", False),
                          ("para", False), ("ir", False), ("embora", False), ("AGORA?", True)])
        self.assertEqual([d for _, d in destaques("Comenta AMÉM")], [False, True])

    def test_som_da_cena_pelo_prompt(self):
        from .sons import escolher
        self.assertEqual(escolher({"prompt": "old woman inside a stone house at night, single oil lamp light"}), ["casa", "lamparina"])
        self.assertEqual(escolher({"prompt": "shepherd boy with his flock of sheep on a green hill"}), ["vento", "ovelhas"])
        self.assertEqual(escolher({"prompt": "fishermen pulling nets on a boat, sea waves"}), ["mar"])
        self.assertEqual(escolher({"prompt": "oil lamp on a hill road"}), ["vento"])      # lamparina só em casa/noite
        self.assertEqual(escolher({"prompt": "sea", "som": "noite+fogo"}), ["noite", "fogo"])
        self.assertEqual(escolher({"prompt": "sea", "som": ""}), [])

    def test_trilha_de_ambiente(self):
        from . import sons
        if not os.path.exists(os.path.join(sons.PASTA, "vento.wav")):
            self.skipTest("biblioteca de sons não construída")
        saida = os.path.join(self.dir, "amb.wav")
        planos = [{"img": "cena01_v", "s": 0, "e": 2}, {"img": "cena02_v", "s": 2, "e": 4}]
        cred = sons.trilha({1: {"prompt": "desert road"}, 2: {"prompt": "torch-lit night"}}, planos, 4, saida)
        self.assertAlmostEqual(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", saida],
                                                    capture_output=True, text=True).stdout), 4, places=1)
        self.assertTrue(any("CC BY 4.0" in c for c in cred))   # fogo exige crédito

    def test_linha_do_tempo_em_quadros_inteiros(self):
        P = self.s.parte(1); os.makedirs(os.path.join(P, "voz"))
        for nome, d in (("cena01", 1.23), ("cena02", 2.01), ("cartao", 1.5)):
            ff("-f", "lavfi", "-i", "sine=f=300", "-t", str(d), "-ar", "44100", "-ac", "1", os.path.join(P, "voz", nome + ".wav"))
        json.dump([{"n": 1, "frase": "x", "palavras": [{"w": "x", "t": 0, "d": 1}]},
                   {"n": 2, "frase": "y", "palavras": [{"w": "y", "t": 0, "d": 1}]}],
                  open(os.path.join(P, "tempos.json"), "w", encoding="utf-8"))
        segs, _, q_cartao, total = montagem.linha_do_tempo(self.s, 1, P)
        for sg in segs:
            self.assertAlmostEqual(sg["t0"] * montagem.FPS, round(sg["t0"] * montagem.FPS), places=6)
            self.assertGreaterEqual(sg["pausa"], montagem.PAUSA - 1e-6)
        self.assertAlmostEqual(total, segs[-1]["t1"] + q_cartao / montagem.FPS, places=6)

    def test_conferencia_reprova_video_errado(self):
        arq = os.path.join(self.dir, "v.mp4")
        ff("-f", "lavfi", "-i", "color=c=black:s=320x240:r=30:d=2", "-f", "lavfi", "-i", "sine=f=300:d=2",
           "-c:v", "libx264", "-c:a", "aac", "-shortest", arq)
        problemas = qualidade.conferir_video(arq, 1080, 1920)
        self.assertTrue(any("resolução" in p for p in problemas))
        self.assertTrue(any("tela preta" in p for p in problemas))
        self.assertTrue(any("volume" in p for p in problemas))


class Respirar(unittest.TestCase):
    """Pausas do ritmo calmo: silêncio entra depois de ponto/vírgula e os tempos das palavras andam junto."""

    def test_insere_pausas_e_desloca_tempos(self):
        import wave
        import numpy as np
        from estudio.narracao import respirar
        sr = 16000
        tom = lambda d: (np.sin(np.linspace(0, d * 2 * np.pi * 200, int(d * sr))) * 8000).astype(np.int16)
        mudo = lambda d: np.zeros(int(d * sr), np.int16)
        x = np.concatenate([tom(0.5), mudo(0.1), tom(0.5), mudo(0.1), tom(0.5)])
        with tempfile.TemporaryDirectory() as d:
            arq = os.path.join(d, "f.wav")
            with wave.open(arq, "wb") as wf:
                wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(x.tobytes())
            pal = [{"w": "Um.", "t": 0.0, "d": 0.5}, {"w": "dois,", "t": 0.6, "d": 0.5}, {"w": "três", "t": 1.2, "d": 0.5}]
            novos = respirar(arq, pal, 0.4, 0.2)
            with wave.open(arq) as wf:
                self.assertAlmostEqual(wf.getnframes() / sr, 1.7 + 0.6, places=2)
            self.assertEqual([p["t"] for p in novos], [0.0, 1.0, 1.8])

    def test_nao_corta_onde_ainda_ha_voz(self):
        """Palavras coladas (sem silêncio entre elas): cortar ali estala e pica a palavra (12/12)."""
        import wave
        import numpy as np
        from estudio.narracao import respirar
        sr = 16000
        x = (np.sin(np.linspace(0, 1.0 * 2 * np.pi * 200, sr)) * 8000).astype(np.int16)
        with tempfile.TemporaryDirectory() as d:
            arq = os.path.join(d, "f.wav")
            with wave.open(arq, "wb") as wf:
                wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(x.tobytes())
            pal = [{"w": "Um.", "t": 0.0, "d": 0.5}, {"w": "dois", "t": 0.5, "d": 0.5}]
            novos = respirar(arq, pal, 0.4, 0.2)
            with wave.open(arq) as wf:
                self.assertEqual(wf.getnframes(), sr)
            self.assertEqual([p["t"] for p in novos], [0.0, 0.5])

    def test_emenda_sem_degrau(self):
        """Ruído baixo de fundo antes da pausa: a emenda desce suave até o silêncio (sem estalo)."""
        import wave
        import numpy as np
        from estudio.narracao import respirar
        sr = 16000
        rng = np.random.default_rng(1)
        tom = lambda d: (np.sin(np.linspace(0, d * 2 * np.pi * 200, int(d * sr))) * 8000).astype(np.int16)
        fundo = lambda d: (rng.standard_normal(int(d * sr)) * 150).astype(np.int16)  # ~ -47 dB
        x = np.concatenate([tom(0.5), fundo(0.1), tom(0.5)])
        with tempfile.TemporaryDirectory() as d:
            arq = os.path.join(d, "f.wav")
            with wave.open(arq, "wb") as wf:
                wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(x.tobytes())
            respirar(arq, [{"w": "Um.", "t": 0.0, "d": 0.5}, {"w": "dois", "t": 0.6, "d": 0.5}], 0.4, 0.2)
            with wave.open(arq) as wf:
                y = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(float)
            self.assertEqual(len(y), len(x) + int(0.4 * sr))   # a pausa entrou
            z = np.r_[0, (y == 0).astype(int), 0]
            inicios, fins = np.nonzero(np.diff(z) == 1)[0], np.nonzero(np.diff(z) == -1)[0]
            ini, fim = max(zip(inicios, fins), key=lambda p: p[1] - p[0])   # a pausa = maior trecho mudo
            for k in (ini, fim):   # nas duas pontas o som chega ao silêncio sem degrau
                self.assertLess(np.abs(np.diff(y[k - 5:k + 5])).max(), 60)


if __name__ == "__main__":
    unittest.main()
