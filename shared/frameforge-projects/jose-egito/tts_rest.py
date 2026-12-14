import asyncio,edge_tts,json,os
D=os.path.dirname(os.path.abspath(__file__))
cfg=json.load(open(os.path.join(D,"voz_cfg.json"),encoding="utf8"))
for n,t in cfg["blocos"]:
    p=os.path.join(D,"voz",n+".mp3")
    if os.path.exists(p) and os.path.getsize(p)>1000: continue
    asyncio.run(edge_tts.Communicate(t,"pt-BR-AntonioNeural",rate="-8%",pitch="-6Hz").save(p)); print("ok",n,flush=True)
print("done")
