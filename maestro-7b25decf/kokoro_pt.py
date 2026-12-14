import os, sys, numpy as np, soundfile as sf
os.environ.setdefault("HF_HOME", r"D:\tts2\hf")
from kokoro import KPipeline

TEXT = ("Rute respondeu: Não insistas comigo para que te deixe e me afaste de ti. "
        "Porque aonde quer que tu fores, irei eu; e onde quer que pousares, pousarei eu. "
        "O teu povo é o meu povo, e o teu Deus é o meu Deus.")
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
os.makedirs(OUT, exist_ok=True)

for voice in ["pm_alex", "pm_santa", "pf_dora"]:
    try:
        pipe = KPipeline(lang_code="p", repo_id="hexgrad/Kokoro-82M")
        chunks = []
        for _, _, audio in pipe(TEXT, voice=voice, speed=0.95):
            chunks.append(audio)
        if not chunks:
            print("VAZIO", voice); continue
        a = np.concatenate(chunks)
        p = os.path.join(OUT, f"kokoro_{voice}.wav")
        sf.write(p, a, 24000)
        print("OK", voice, p, round(len(a)/24000, 1), "s")
    except Exception as e:
        print("FALHOU", voice, type(e).__name__, e)
