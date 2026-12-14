
import os,json,urllib.request,base64,time
D=r"C:\Users\João\agentes\os-xilas\shared\video\yt-filho-prodigo"
J=json.load(open(D+r"\cenas.json",encoding="utf8"))
STY=J["style"]; key=os.environ["GOOGLE_IMAGE_KEY"]
for i,p in enumerate(J["cenas"],1):
    out=D+r"\img\c%02d.png"%i
    if os.path.exists(out): continue
    url="https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent?key="+key
    body={"contents":[{"parts":[{"text":STY+"\nScene: "+p}]}],"generationConfig":{"responseModalities":["IMAGE"],"imageConfig":{"aspectRatio":"16:9"}}}
    for a in range(3):
        try:
            d=json.loads(urllib.request.urlopen(urllib.request.Request(url,json.dumps(body).encode(),{"Content-Type":"application/json"}),timeout=180).read())
            ok=False
            for pt in d["candidates"][0]["content"]["parts"]:
                if "inlineData" in pt:
                    open(out,"wb").write(base64.b64decode(pt["inlineData"]["data"])); ok=True; break
            if ok: break
            print("noimg",i,str(d)[:300],flush=True)
        except Exception as e:
            print("err",i,e,flush=True); time.sleep(4)
print("DONE",flush=True)
