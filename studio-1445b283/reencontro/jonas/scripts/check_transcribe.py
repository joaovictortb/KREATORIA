import sys, glob
from faster_whisper import WhisperModel
m = WhisperModel("base", device="cpu", compute_type="int8", download_root="C:/Users/João/agentes/os-xilas/shared/whisper")
for f in sorted(glob.glob(sys.argv[1] + "/cena*.mp3")):
    segs, _ = m.transcribe(f, language="pt")
    print(f.split("/")[-1], "|", " ".join(s.text.strip() for s in segs))
