"""Testes do coletor: python -I -m unittest test_coletor (dentro de servidor/)."""
import json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parent))
import coletor as c


class Funcoes(unittest.TestCase):
    def test_progresso(self):
        self.assertEqual(c.progresso(["Gerando: 45%|####  | 9/20"]), 45)
        self.assertEqual(c.progresso(["cena 3 de 12 pronta"]), 25)
        self.assertEqual(c.progresso(["salmo91 0 h ok 19s"]), None)

    def test_limpar(self):
        self.assertEqual(c.limpar("OPENAI_API_KEY=abc"), "")
        self.assertEqual(c.limpar("Authorization: Bearer x"), "")
        self.assertIn("•••", c.limpar("hash a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8"))
        self.assertEqual(c.limpar("reflexao 4 v ok 371s"), "reflexao 4 v ok 371s")

    def test_funcao(self):
        self.assertEqual(c.funcao_de("imgs.py"), "Gerando imagens")
        self.assertEqual(c.funcao_de("narr.py"), "Gerando voz")
        self.assertEqual(c.funcao_de("build.py"), "Editando o vídeo")
        self.assertEqual(c.funcao_de("ltx_cena.py"), "Animando cenas")

    def test_acao(self):
        self.assertEqual(c.acao_de_ferramenta("Bash", {"description": "List files"}), "List files")
        self.assertEqual(c.acao_de_ferramenta("Read", {"file_path": r"C:\x\.env"}), "Lendo arquivo")
        self.assertEqual(c.acao_de_ferramenta("mcp__agentes__browser_click", {}), "Usando o navegador")


class Ponta(unittest.TestCase):
    """Um trabalho de verdade numa pasta de agente falsa: início, fim e erro sem registro manual."""

    def test_inicio_fim_erro(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            raiz = Path(tmp) / "os-xilas"
            pasta = raiz / "teste-0123abcd" / "proj"
            pasta.mkdir(parents=True)
            (raiz / "shared" / "video").mkdir(parents=True)
            ok = pasta / "gera_imgs.py"
            ok.write_text("import time\nfor i in range(1,8):\n print(f'{i}/7', flush=True); time.sleep(1)\n")
            ruim = pasta / "render_falha.py"
            ruim.write_text("import time\ntime.sleep(6)\nraise SystemExit(3)\n")
            col = c.Coletor(raiz=raiz, sessoes=Path(tmp) / "nada", dados=Path(tmp) / "dados")
            col.passo()
            log = open(pasta / "gera.log", "w")
            p1 = subprocess.Popen([sys.executable, str(ok)], cwd=pasta, stdout=log)
            p2 = subprocess.Popen([sys.executable, str(ruim)], cwd=pasta)
            visto_agora, t0 = False, time.time()
            while time.time() - t0 < 20:
                col.passo()
                rot = [t["rotulo"] for card in col.estado["agora"] for t in card["trabalhos"]]
                if "gera_imgs.py" in rot and not visto_agora:
                    visto_agora = True
                    nasceu = psutil.Process(p1.pid).create_time() if p1.poll() is None else t0
                    self.assertLess(time.time() - nasceu, 5)
                if p1.poll() is not None and p2.poll() is not None and not col.trabalhos:
                    break
                time.sleep(0.5)
            log.close()
            col.passo()
            self.assertTrue(visto_agora)
            terminou = {h["rotulo"]: h for h in col.estado["terminou"]}
            erros = {h["rotulo"]: h for h in col.estado["erros"]}
            self.assertIn("gera_imgs.py", terminou)
            self.assertEqual(terminou["gera_imgs.py"]["agente"], "teste")
            self.assertEqual(terminou["gera_imgs.py"]["ultimaLinha"], "7/7")
            self.assertIn("render_falha.py", erros)
            self.assertEqual(erros["render_falha.py"]["codigo"], 3)
            self.assertTrue((Path(tmp) / "dados" / "historico.json").exists())


if __name__ == "__main__":
    unittest.main()
