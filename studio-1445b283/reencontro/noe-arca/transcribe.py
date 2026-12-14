import os,json,sys,subprocess
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
for k in list(os.environ):
    if k.startswith(('HF_','HUGGING','TORCH','XDG')) and 'TOKEN' not in k: os.environ[k]=os.environ[k].strip('"')
os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'; os.environ['HF_HUB_DISABLE_XET']='1'
from faster_whisper import WhisperModel
m=WhisperModel('base',device='cpu',compute_type='int8')
D=os.path.dirname(os.path.abspath(__file__))
N=int(sys.argv[1]) if len(sys.argv)>1 else 6
R={}
for i in range(1,N+1):
    a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',os.path.join(D,'voz','v%02d.mp3'%i),'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True).stdout,np.float32)
    s,_=m.transcribe(a,language='pt',word_timestamps=True)
    R[i]=[(w.word.strip(),w.start,w.end) for x in s for w in x.words]
    print(i,' '.join(w[0] for w in R[i]),flush=True)
    json.dump(R,open(os.path.join(D,'asr.json'),'w',encoding='utf8'),ensure_ascii=False)
print('DONE')
