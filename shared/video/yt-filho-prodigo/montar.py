
import os,sys,json,subprocess
D=r"C:\Users\João\agentes\os-xilas\shared\video\yt-filho-prodigo"
GRAVE=("rubberband=pitch=0.935:formant=shifted:transients=crisp,highpass=f=62,equalizer=f=95:t=q:w=1.0:g=3.0,equalizer=f=220:t=q:w=1.2:g=1.2,equalizer=f=3200:t=q:w=1.5:g=-1.5,deesser=i=0.4,acompressor=threshold=-22dB:ratio=3:attack=10:release=200,loudnorm=I=-15.5:TP=-1.5:LRA=9")
def dur(p):
    return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",p],capture_output=True,text=True).stdout.strip())
os.makedirs(D+r"\seg",exist_ok=True)
segs=[]
for i in range(1,12):
    a=D+r"\seg\a%02d.wav"%i; v=D+r"\seg\s%02d.mp4"%i
    subprocess.run(["ffmpeg","-y","-v","error","-i",D+r"\voz\v%02d.mp3"%i,"-af","atempo=1.12,"+GRAVE+",apad=pad_dur=0.7","-ar","44100","-ac","2",a],check=True)
    d=dur(a); fr=int(d*25)+2
    z="zoompan=z='1+0.0004*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=%d:s=1920x1080:fps=25"%fr if i%2 else "zoompan=z='1.12-0.0004*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=%d:s=1920x1080:fps=25"%fr
    subprocess.run(["ffmpeg","-y","-v","error","-i",D+r"\img\c%02d.png"%i,"-i",a,"-vf","scale=3840:-2,"+z+",fade=t=in:st=0:d=0.5,format=yuv420p","-c:v","libx264","-preset","medium","-crf","20","-c:a","aac","-b:a","192k","-shortest",v],check=True)
    segs.append(v); print("seg",i,round(d,1),flush=True)
open(D+r"\list.txt","w").write("".join("file '%s'\n"%s.replace("\\","/") for s in segs))
subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",D+r"\list.txt","-c","copy",D+r"\sem_musica.mp4"],check=True)
subprocess.run(["python",r"C:\Users\João\agentes\os-xilas\shared\imagens\scripts\mix_pad_ambiente.py",D+r"\sem_musica.mp4",D+r"\filho_prodigo_explicado_16x9.mp4","0.30"],check=True)
print("DONE",dur(D+r"\filho_prodigo_explicado_16x9.mp4"),flush=True)
