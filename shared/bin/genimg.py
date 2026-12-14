#!/usr/bin/env python3
"""Gera imagem gratis via Pollinations (modelo flux, sem chave).
Uso: python genimg.py "prompt" [saida.png] [largura] [altura] [seed]
"""
import sys, urllib.request, urllib.parse, urllib.error, time


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    prompt = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "imagem.png"
    w = sys.argv[3] if len(sys.argv) > 3 else "1024"
    h = sys.argv[4] if len(sys.argv) > 4 else "1024"
    q = f"width={w}&height={h}&model=flux&nologo=true"
    if len(sys.argv) > 5:
        q += f"&seed={sys.argv[5]}"
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt) + "?" + q
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            r = urllib.request.urlopen(req, timeout=120)
            with open(out, "wb") as f:
                f.write(r.read())
            print(out)
            return
        except urllib.error.HTTPError as e:
            if e.code in (429, 502, 503) and i < 2:
                time.sleep(5 * (i + 1))
                continue
            sys.exit(f"erro HTTP {e.code}")


main()
