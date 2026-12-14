# -*- coding: utf-8 -*-
"""Narração MiniMax (speech-2.8-hd). Uso: py -I tts.py <texto.txt> <saida.mp3> [speed]
Chave na variável de ambiente MINIMAX_API_KEY (nunca impressa)."""
import json, os, sys, urllib.request

VOICE = "Portuguese_Deep-VoicedGentleman"  # voz masculina grave, senhor de idade
HOST = "https://api.minimax.io"            # host internacional (minimaxi.com rejeita chave internacional)


def synth(text, out, speed=1.3, emotion="calm"):
    key = os.environ["MINIMAX_API_KEY"]
    body = {
        "model": "speech-2.8-hd",
        "text": text,
        "stream": False,
        "language_boost": "Portuguese",
        "voice_setting": {"voice_id": VOICE, "speed": speed, "vol": 1.0, "pitch": 0, "emotion": emotion},
        "audio_setting": {"sample_rate": 44100, "bitrate": 128000, "format": "mp3", "channel": 1},
    }
    req = urllib.request.Request(
        HOST + "/v1/t2a_v2",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as r:
        res = json.loads(r.read().decode("utf-8"))
    st = res.get("base_resp", {}).get("status_code")
    if st not in (0, None):
        raise RuntimeError("MiniMax TTS erro %s: %s" % (st, res.get("base_resp", {}).get("status_msg")))
    audio = bytes.fromhex(res["data"]["audio"])
    with open(out, "wb") as f:
        f.write(audio)
    return len(audio)


if __name__ == "__main__":
    txt = open(sys.argv[1], encoding="utf-8").read().strip()
    speed = float(sys.argv[3]) if len(sys.argv) > 3 else 1.3
    print(synth(txt, sys.argv[2], speed=speed), "bytes")
