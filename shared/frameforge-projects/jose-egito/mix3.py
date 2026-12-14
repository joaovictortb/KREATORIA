import subprocess,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
for t in "hv":
    r=subprocess.run(["ffmpeg","-y","-loglevel","error","-i",f"out/{t}_raw.mp4","-i","public/data/narration.wav","-i","out/amb.wav","-filter_complex","[1:a]volume=1.0[n];[2:a]volume=1.0[m];[n][m]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]","-map","0:v","-map","[a]","-c:v","libx264","-crf","23","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-shortest",f"out/jose_{t}.tmp.mp4"],capture_output=True,text=True)
    print(t,r.returncode,r.stderr[-300:],flush=True)
    if r.returncode==0: os.replace(f"out/jose_{t}.tmp.mp4",f"out/jose_{t}.mp4")
print("MIX3DONE",flush=True)
