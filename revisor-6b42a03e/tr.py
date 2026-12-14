import sys
sys.path.append('D:/agentes/os-xilas/shared/pylibs')
from faster_whisper import WhisperModel
m=WhisperModel('D:/caches/hf/hub/models--Systran--faster-whisper-small/snapshots/536b0662742c02347bc0e980a01041f333bce120',device='cpu',compute_type='int8')
for f in sys.argv[1:]:
    print('##',f)
    import wave,numpy as np
    a=np.frombuffer(wave.open(f).readframes(10**8),np.int16).astype(np.float32)/32768
    for s in m.transcribe(a,language='pt',vad_filter=False,condition_on_previous_text=False)[0]:
        print(f'{s.start:.1f}-{s.end:.1f} {s.text}')
