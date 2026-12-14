"""Baixa um checkpoint de imagem em partes, com retomada e log de progresso.
Uso: python scripts/baixar_modelo.py <url> <destino>
"""
import sys, os, time, urllib.request

url = sys.argv[1]
dest = sys.argv[2]
os.makedirs(os.path.dirname(dest), exist_ok=True)
log = dest + ".log"

CHUNK = 1 << 21  # 2 MB

def logline(msg):
    with open(log, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")

def total_size():
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
        r = urllib.request.urlopen(req, timeout=60)
        return int(r.headers.get("Content-Length") or 0)
    except Exception as e:
        logline(f"HEAD falhou: {e}")
        return 0

total = total_size()
logline(f"inicio total={total}")

for tentativa in range(60):
    done = os.path.getsize(dest) if os.path.exists(dest) else 0
    if total and done >= total:
        logline("concluido")
        break
    headers = {"User-Agent": "Mozilla/5.0"}
    if done:
        headers["Range"] = f"bytes={done}-"
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120)
        mode = "ab" if done and r.status == 206 else "wb"
        with open(dest, mode) as f:
            while True:
                b = r.read(CHUNK)
                if not b:
                    break
                f.write(b)
                done += len(b)
                if done % (100 * CHUNK) < CHUNK:
                    pct = f"{100*done/total:.1f}%" if total else "?"
                    logline(f"{done/1e6:.0f} MB {pct}")
    except Exception as e:
        logline(f"erro: {type(e).__name__} {e}")
        time.sleep(5)
logline("fim")
