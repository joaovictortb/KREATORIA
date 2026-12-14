
import asyncio,edge_tts,json
D=r"C:\Users\João\agentes\os-xilas\shared\frameforge-projects\jose-egito"
cfg=json.load(open(D+r"\voz_cfg.json",encoding="utf8"))
n,t=cfg["blocos"][-1]
asyncio.run(edge_tts.Communicate(t,"pt-BR-AntonioNeural",rate="-8%",pitch="-6Hz").save(D+r"\voz\"+n+".mp3"))
print("done",n)
