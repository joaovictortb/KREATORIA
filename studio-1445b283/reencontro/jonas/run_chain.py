# -*- coding: utf-8 -*-
import subprocess, json, os, sys
R = r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas"
sys.path.insert(0, R)
from parse_parte import parse
env = dict(os.environ, PYTHONIOENCODING='utf-8', HF_HUB_DISABLE_XET='1')
def log(m):
    print(m, flush=True)
for N in (1, 2):
    esc = {f"{c['n']:02d}": 9 for c in parse(N) if 'Jonas' in c['pers']}
    json.dump(esc, open(os.path.join(R, f'p{N}', 'escolha.json'), 'w'))
    log(f'== gen_ipa {N}')
    subprocess.run(['python', '-I', os.path.join(R, 'gen_ipa.py'), str(N)], env=env, cwd=R)
for N in (1, 2):
    log(f'== card {N}')
    subprocess.run(['python', '-I', os.path.join(R, 'card_charon.py'), str(N)], env=env, cwd=R)
for N in (1, 2):
    log(f'== build {N}')
    r = subprocess.run(['python', '-I', os.path.join(R, 'build_p.py'), str(N)], env=env, cwd=R, capture_output=True)
    log(r.stdout.decode('utf-8','replace')[-800:]); log(r.stderr.decode('utf-8','replace')[-1500:])
log('ALL DONE')
