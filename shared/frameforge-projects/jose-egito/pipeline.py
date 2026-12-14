
import os,subprocess,shutil,json,sys
D=os.path.dirname(os.path.abspath(__file__)); os.chdir(D)
T=json.load(open(r"public\data\lines.json",encoding="utf8"))["duration"]
def sh(c):
    print(">>",c,flush=True); r=subprocess.run(c,shell=True); print("rc",r.returncode,flush=True); return r.returncode
# ambiente: pad suave + vento leve
if not os.path.exists("out"): os.makedirs("out")
sh(f'ffmpeg -y -loglevel error -f lavfi -i "sine=f=110:d={T}" -f lavfi -i "sine=f=164.81:d={T}" -f lavfi -i "sine=f=220:d={T}" -f lavfi -i "sine=f=277.18:d={T}" -f lavfi -i "anoisesrc=c=brown:a=0.5:d={T}" -filter_complex "[0][1][2][3]amix=inputs=4:normalize=0,tremolo=f=0.15:d=0.4,lowpass=f=900,volume=0.5[p];[4]lowpass=f=500,tremolo=f=0.07:d=0.6,volume=0.5[w];[p][w]amix=inputs=2:normalize=0,afade=t=in:d=3,afade=t=out:st={T-3}:d=3,volume=0.12[m]" -map "[m]" -ar 24000 -ac 1 out\\amb.wav')
for tag,sb in (("h","sb_h.json"),("v","sb_v.json")):
    shutil.copy(sb,r"public\storyboard.json")
    if sh(f'npx tsx tools/render.ts video --out=out/{tag}_raw.mp4')!=0: continue
    sh(f'ffmpeg -y -loglevel error -i out\\{tag}_raw.mp4 -i public\\data\\narration.wav -i out\\amb.wav -filter_complex "[1:a]volume=1.0[n];[2:a]volume=1.0[m];[n][m]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]" -map 0:v -map "[a]" -c:v libx264 -crf 23 -preset medium -pix_fmt yuv420p -c:a aac -b:a 160k -shortest out\\jose_{tag}.mp4')
print("ALLDONE",flush=True)
