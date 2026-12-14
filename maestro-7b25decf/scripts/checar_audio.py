"""Transcreve a narração de um vídeo para conferir o texto falado (verificação por 'escuta').
Uso: set GOOGLE_IMAGE_KEY=... && python checar_audio.py <video.mp4>
Modelo: gemini-3.5-transcribe (gemini-2.5-flash retorna 404 nesta conta).
"""
import base64, json, os, subprocess, sys, tempfile, urllib.request

MODEL = "gemini-3.5-transcribe"


def extrair_wav(video: str) -> str:
    wav = os.path.join(tempfile.gettempdir(), "audio_check_16k.wav")
    subprocess.run(["ffmpeg", "-y", "-i", video, "-ac", "1", "-ar", "16000", "-vn", wav],
                   capture_output=True, check=True)
    return wav


def transcrever(wav: str, prompt: str = "Transcreva o áudio literalmente em português, sem comentários.") -> str:
    key = os.environ["GOOGLE_IMAGE_KEY"]
    b64 = base64.b64encode(open(wav, "rb").read()).decode()
    payload = {"contents": [{"parts": [
        {"text": prompt},
        {"inline_data": {"mime_type": "audio/wav", "data": b64}},
    ]}]}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={key}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        d = json.loads(r.read().decode())
    return "".join(p.get("text", "") for c in d.get("candidates", [])
                   for p in c.get("content", {}).get("parts", []))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("uso: python checar_audio.py <video.mp4>")
    print(transcrever(extrair_wav(sys.argv[1])))
