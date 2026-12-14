
import subprocess,os,json
os.chdir(r"C:\Users\João\agentes\os-xilas\shared\frameforge-projects\jose-egito")
T=json.load(open(r"public\\data\\lines.json",encoding="utf8"))["duration"]
def sh(a):
    r=subprocess.run(a,capture_output=True,text=True); print(r.returncode,r.stderr[-300:],flush=True); return r.returncode
fc=f"[0][1][2][3]amix=inputs=4:normalize=0,tremolo=f=0.15:d=0.4,lowpass=f=900,volume=0.5[p];[4]lowpass=f=500,tremolo=f=0.1:d=0.6,volume=0.5[w];[p][w]amix=inputs=2:normalize=0,afade=t=in:d=3,afade=t=out:st={T-3}:d=3,volume=0.12[m]"
a=["ffmpeg","-y","-loglevel","error"]
for f in (110,164.81,220,277.18): a+=["-f","lavfi","-i",f"sine=f={f}:d={T}"]
a+=["-f","lavfi","-i",f"anoisesrc=c=brown:a=0.5:d={T}","-filter_complex",fc,"-map","[m]","-ar","24000","-ac","1",r"out\\amb.wav"]
if sh(a)==0:
    for t in "hv":
        sh(["ffmpeg","-y","-loglevel","error","-i",f"out\\\\{t}_raw.mp4","-i",r"public\\data\\narration.wav","-i",r"out\\amb.wav","-filter_complex","[1:a]volume=1.0[n];[2:a]volume=1.0[m];[n][m]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]","-map","0:v","-map","[a]","-c:v","libx264","-crf","23","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest",f"out\\\\jose_{t}.mp4"])
print("MIXDONE",flush=True)
