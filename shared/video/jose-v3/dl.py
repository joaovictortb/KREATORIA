import os,urllib.request,threading,queue,time
D=r"D:\models\ltx"; H='https://huggingface.co/'
F=[('Lightricks/LTX-Video','ltxv-2b-0.9.8-distilled-fp8.safetensors'),('comfyanonymous/flux_text_encoders','t5xxl_fp8_e4m3fn.safetensors'),
('Lightricks/LTX-Video','tokenizer/spiece.model'),('Lightricks/LTX-Video','tokenizer/tokenizer_config.json'),('Lightricks/LTX-Video','tokenizer/special_tokens_map.json'),('Lightricks/LTX-Video','tokenizer/added_tokens.json'),
('Lightricks/LTX-Video','text_encoder/config.json')]
C=32*1024*1024
for repo,path in F:
    out=os.path.join(D,path.replace('/',os.sep)); os.makedirs(os.path.dirname(out),exist_ok=True)
    if os.path.exists(out): continue
    url=H+repo+'/resolve/main/'+path
    r=urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=0-0'}),timeout=60)
    n=int(r.headers['Content-Range'].split('/')[1])
    with open(out+'.part','wb') as f: f.truncate(n)
    q=queue.Queue()
    for a in range(0,n,C): q.put((a,min(a+C,n)-1))
    done=[0]
    def w():
        while True:
            try: a,b=q.get_nowait()
            except queue.Empty: return
            pos=a
            while pos<=b:
                try:
                    r=urllib.request.urlopen(urllib.request.Request(url,headers={'Range':f'bytes={pos}-{b}'}),timeout=60)
                    with open(out+'.part','r+b') as f:
                        f.seek(pos)
                        while True:
                            d=r.read(65536)
                            if not d: break
                            f.write(d); pos+=len(d); done[0]+=len(d)
                except Exception as e:
                    time.sleep(3)
    T=[threading.Thread(target=w) for _ in range(24)]; [t.start() for t in T]
    while any(t.is_alive() for t in T):
        time.sleep(15); print(path,done[0]*100//n,'%',flush=True)
    os.replace(out+'.part',out)
print('DONE',flush=True)
