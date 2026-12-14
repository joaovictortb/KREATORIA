# -*- coding: utf-8 -*-
"""Gera a narracao do Reel do Filho prodigo (Lucas 15:20) em 7 blocos,
com o MESMO tratamento de voz do reel-rute-v7 (atempo 1.18 + GRAVE)."""
import os, sys, json, subprocess
sys.path.insert(0, r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts")
import tts_gemini

OUT = r"C:\Users\João\agentes\os-xilas\shared\video\reel-filho-prodigo\_voz"
os.makedirs(OUT, exist_ok=True)

STYLE = ("Leia em portugues do Brasil com voz masculina grave, de homem mais velho, narrador de Biblia: "
         "voz quente, rouca de idade, intima, como um avo contando uma historia serio e comovido. "
         "Ritmo calmo, pausas curtas e naturais nas virgulas e nos pontos, diccao clara, sem pressa, "
         "sem tom de propaganda e sem exagero dramatico. Nao leia estas instrucoes em voz alta. "
         "Leia apenas o texto a seguir:")
ATEMPO = "1.18"
GRAVE = ("rubberband=pitch=0.935:formant=shifted:transients=crisp,"
         "highpass=f=62,"
         "equalizer=f=95:t=q:w=1.0:g=3.0,"
         "equalizer=f=220:t=q:w=1.2:g=1.2,"
         "equalizer=f=3200:t=q:w=1.5:g=-1.5,"
         "deesser=i=0.4,"
         "acompressor=threshold=-22dB:ratio=3:attack=10:release=200,"
         "loudnorm=I=-15.5:TP=-1.5:LRA=9")

BLOCOS = [
 ("b0", "Ele voltou sem nada. E o pai correu."),
 ("b1", "Jesus contou essa história em Lucas quinze."),
 ("b2", "O filho pegou a herança, foi embora e gastou tudo. Passou fome."),
 ("b3", "Caiu em si e decidiu voltar. No caminho, ensaiou o pedido de perdão."),
 ("b4", "E, levantando-se, foi para seu pai; e, quando ainda estava longe, viu-o seu pai, "
        "e se moveu de íntima compaixão, e, correndo, lançou-se-lhe ao pescoço, e o beijou."),
 ("b5", "O pai não esperou ele chegar. Viu de longe. E correu."),
 ("b6", "Manda pra quem precisa saber que ainda dá pra voltar. E comenta amém."),
]

def dur(p):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",p],
                       capture_output=True, text=True)
    return float(r.stdout.strip())

res = {}
for name, txt in BLOCOS:
    raw = os.path.join(OUT, name + "_raw.mp3")
    proc = os.path.join(OUT, name + ".wav")
    if os.path.exists(proc) and dur(proc) > 0.5:
        print(name, "ja existe, pulando", flush=True)
    else:
        tts_gemini.synth(txt, raw, voice="Charon", style=STYLE)
        subprocess.run(["ffmpeg","-y","-v","error","-i",raw,"-af",
                        "atempo=%s,%s" % (ATEMPO, GRAVE),"-ar","44100","-ac","2",proc], check=True)
        print(name, "ok", flush=True)
    res[name] = round(dur(proc), 3)

json.dump(res, open(os.path.join(OUT,"_durations.json"),"w",encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
print("TOTAL FALA: %.2fs" % sum(res.values()))
