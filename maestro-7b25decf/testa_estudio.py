"""Sobe o estúdio por 2 minutos na porta 8768, só para conferir a tela."""
import sys, threading, time
sys.dont_write_bytecode = True
sys.path.insert(0, r"C:\Users\João\agentes\os-xilas\shared\bin")
import estudio
estudio.PORT = 8768
srv = estudio.Server(("127.0.0.1", 8768), estudio.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
time.sleep(120)
srv.shutdown()
