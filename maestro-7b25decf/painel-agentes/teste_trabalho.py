"""Trabalho de teste do painel: gera 6 imagens com progresso no log; com --falhar, quebra no meio."""
import sys, time
from pathlib import Path

saida = Path(__file__).resolve().parent / "teste_saida"
saida.mkdir(exist_ok=True)
pausa = float(sys.argv[sys.argv.index("--pausa") + 1]) if "--pausa" in sys.argv else 2
for i in range(1, 7):
    time.sleep(pausa)
    try:
        from PIL import Image
        Image.new("RGB", (256, 256), (40 * i, 60, 200 - 25 * i)).save(saida / f"img{i}.png")
    except ImportError:
        (saida / f"img{i}.png").write_bytes(b"")
    print(f"imagem {i}/6 pronta", flush=True)
    if "--falhar" in sys.argv and i == 3:
        raise RuntimeError("falha de teste no meio da geração")
print("tudo pronto", flush=True)
