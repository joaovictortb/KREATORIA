"""Importar `app.main` abre o banco. Os testes nunca podem abrir (nem converter) os dados reais."""

import os
import tempfile
from pathlib import Path

os.environ["ESTUDIO_DADOS"] = str(Path(tempfile.mkdtemp(prefix="estudio-testes-")) / "estudio.json")
