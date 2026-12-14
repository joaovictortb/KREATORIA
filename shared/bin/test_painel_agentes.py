import os, sys, tempfile, time, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import painel_agentes as painel
import painel_status as status


class PainelTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.shared = Path(tmp.name).resolve()
        self.pasta = self.shared / "status"

    def criar(self, relativo, texto="x"):
        f = self.shared / relativo
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(texto, encoding="utf-8")
        os.utime(f, (time.time() - 60,) * 2)

    def test_desde_se_mantem_na_mesma_atividade(self):
        status.agora("@Studio", "imagens", "cena 1", projeto="p", pasta=self.pasta)
        primeiro = status.ler(self.pasta / "agente-studio.json", {})["desde"]
        status.agora("studio", "imagens", "cena 2", projeto="p", pasta=self.pasta)
        self.assertEqual(status.ler(self.pasta / "agente-studio.json", {})["desde"], primeiro)

    def test_fim_para_o_agente_e_guarda_resultado(self):
        status.agora("studio", "voz", "narração", pasta=self.pasta)
        status.fim("studio", "falhou", erro=True, pasta=self.pasta)
        studio = painel.agentes(self.pasta, time.time())[1]
        self.assertEqual((studio["estado"], studio["resultado"]["ok"]), ("parado", False))

    def test_estados_sem_registro_e_sem_sinal(self):
        status.agora("studio", "voz", "narração", pasta=self.pasta)
        maestro, studio = painel.agentes(self.pasta, time.time() + painel.SEM_SINAL + 1)
        self.assertEqual((maestro["estado"], studio["estado"]), ("sem_registro", "sem_sinal"))

    def test_entradas_invalidas(self):
        for chamada in (lambda: status.agora("../x", "voz", "t", pasta=self.pasta),
                        lambda: status.agora("studio", "nada", "t", pasta=self.pasta),
                        lambda: status.tarefa("39", "feito", "t", pasta=self.pasta),
                        lambda: status.publicado("t", "r", "javascript:alert(1)", pasta=self.pasta)):
            self.assertRaises(ValueError, chamada)

    def test_so_entrega_midia_das_pastas_permitidas(self):
        for r in ("video/p/img/a.png", "video/p/chave.txt", "fora.png"):
            self.criar(r)
        self.assertIsNotNone(painel.arquivo_permitido("video/p/img/a.png", self.shared))
        for ruim in ("video/p/chave.txt", "fora.png", "video/../fora.png", str(self.shared / "fora.png"), "\0"):
            self.assertIsNone(painel.arquivo_permitido(ruim, self.shared), ruim)

    def test_registros_escondem_linhas_sensiveis(self):
        self.criar("video/p/gen.log", "ok 1\nAPI_KEY=abc\nAuthorization: Bearer z\nok 2")
        self.assertEqual(painel.midias(self.shared, "p")["logs"][0]["linhas"], ["ok 1", "ok 2"])

    def test_lista_imagens_e_vozes(self):
        for r in ("video/p/img/a.png", "video/p/cand/b.png", "video/p/depth/c.png", "video/p/voz/v1.mp3"):
            self.criar(r)
        m = painel.midias(self.shared, "p")
        self.assertEqual((m["totalImagens"], m["totalVozes"]), (2, 1))

    def test_calendario_so_publicados(self):
        self.criar("calendario.md", "| d1 | h | p | Peça A | f | publicado | https://a | rascunho | — |\n"
                                    "| d2 | h | p | Peça B | f | rascunho | — | rascunho | — |")
        itens = painel.publicados(self.shared, self.pasta)["calendario"]
        self.assertEqual([(i["titulo"], i["redes"][0]["link"]) for i in itens], [("Peça A", "https://a")])

    def test_processos_nao_vazam_a_linha_de_comando(self):
        saida = ("python.exe|20|python C:\\x\\gen5.py --key abc\nffmpeg.exe|30|ffmpeg -i a\n"
                 "python.exe|40|python painel_agentes.py")
        self.assertEqual(painel.ler_processos(saida), [
            {"funcao": "Gerando imagens", "programa": "gen5.py", "agente": "", "desde": 20},
            {"funcao": "Editando o vídeo", "programa": "ffmpeg.exe", "agente": "", "desde": 30}])

    def test_processo_e_atribuido_ao_dono_da_pasta_sem_repetir(self):
        comando = "python -I C:\\u\\agentes\\os-xilas\\studio-1445b283\\r\\imgs.py"
        saida = f"python.exe|50|{comando}\npython.exe|45|{comando}"
        self.assertEqual(painel.ler_processos(saida), [
            {"funcao": "Gerando imagens", "programa": "imgs.py", "agente": "studio", "desde": 45}])

    def test_series_do_reencontro_viram_projetos(self):
        reen = self.shared / "reen"
        for r in ("reen/jonas/p1/img/a.png", "reen/jonas/p2/seg/s.mp4", "reen/jonas/p2/final.mp4",
                  "reen/daniel/img/b.png", "reen/tmp/x.png", "reen/jonas/p1/chave.txt"):
            self.criar(r)
        nomes = set(painel.projetos(self.shared, reen))
        self.assertEqual(nomes, {"reencontro/jonas/p1", "reencontro/jonas/p2", "reencontro/daniel"})
        m = painel.midias(self.shared, "reencontro/jonas/p2", reen)
        self.assertEqual([v["nome"] for v in m["videos"]], ["final.mp4"])
        self.assertIn("r=reencontro", m["videos"][0]["url"])
        self.assertIsNotNone(painel.arquivo_permitido("jonas/p1/img/a.png", self.shared, "reencontro", reen))
        for ruim in ("jonas/p1/chave.txt", "../video/x.png", "../../fora.png"):
            self.assertIsNone(painel.arquivo_permitido(ruim, self.shared, "reencontro", reen), ruim)

    def test_intervalo(self):
        self.assertEqual(painel.intervalo("bytes=0-", 10), (0, 9))
        self.assertEqual(painel.intervalo("bytes=-4", 10), (6, 9))
        for ruim in ("", "bytes=20-", "bytes=a-b", "bytes=-"):
            self.assertIsNone(painel.intervalo(ruim, 10), ruim)


if __name__ == "__main__":
    unittest.main()
