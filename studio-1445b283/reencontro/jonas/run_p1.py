import subprocess,os,sys
R=r"D:\agentes\os-xilas\studio-1445b283\reencontro\jonas"
env=dict(os.environ,PYTHONIOENCODING='utf-8',HF_HUB_DISABLE_XET='1')
subprocess.run(['python','-I',os.path.join(R,'gen_ipa.py'),'1'],env=env,cwd=R)
print('== build 1',flush=True)
r=subprocess.run(['python','-I',os.path.join(R,'build_p.py'),'1'],env=env,cwd=R,capture_output=True)
print(r.stdout.decode('utf-8','replace')[-600:]); print(r.stderr.decode('utf-8','replace')[-1200:])
print('ALL DONE',flush=True)
