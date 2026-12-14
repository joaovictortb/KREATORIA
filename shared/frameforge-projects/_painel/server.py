
import os,json,time,http.server,subprocess
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sz(p): return os.path.getsize(p)/1e6 if os.path.exists(p) else 0
def age(p): return time.time()-os.path.getmtime(p) if os.path.exists(p) else 9e9
def status():
    P=os.path.join(B,"jose-egito"); O=os.path.join(P,"out")
    f=lambda n:os.path.join(O,n)
    ytf=os.path.join(P,"youtube_h.txt"); yts=os.path.join(P,"youtube_v.txt")
    def mix(n):
        if os.path.exists(f(n)) and age(f(n))>25 and sz(f(n))>5: return 100
        if os.path.exists(f(n)): return 60
        return 0
    steps=[("Roteiro",100 if os.path.exists(os.path.join(P,"sb_h.json")) else 0),
     ("Voz (13 blocos)",100 if os.path.exists(os.path.join(P,"narr.json")) else 0),
     ("Render 16:9",100 if sz(f("h_raw.mp4"))>50 else 0),
     ("Render vertical",100 if sz(f("v_raw.mp4"))>50 else 0),
     ("Som ambiente",100 if sz(f("amb.wav"))>1 else 0),
     ("Mixagem 16:9",mix("jose_h.mp4")),
     ("Mixagem vertical",mix("jose_v.mp4")),
     ("YouTube 16:9",100 if os.path.exists(ytf) else 0),
     ("YouTube Short",100 if os.path.exists(yts) else 0)]
    tail=""
    for n in ("mix2.log","pipeline.log"):
        p=os.path.join(P,n)
        if os.path.exists(p) and os.path.getsize(p)>0:
            tail=open(p,errors="ignore").read()[-400:]; break
    return {"steps":steps,"pct":round(sum(s[1] for s in steps)/len(steps)),"tail":tail,"now":time.strftime("%H:%M:%S")}
HTML="""<!doctype html><meta charset=utf-8><title>Progresso</title><body style="font-family:sans-serif;background:#111;color:#eee;max-width:620px;margin:30px auto">
<h2>José do Egito</h2><div style="background:#333;border-radius:8px;height:28px"><div id=t style="height:28px;border-radius:8px;background:#4caf50;width:0;text-align:center;line-height:28px"></div></div><div id=s></div><pre id=l style="color:#999;font-size:11px;white-space:pre-wrap"></pre><small id=n></small>
<script>async function r(){let d=await (await fetch('/s')).json();t.style.width=d.pct+'%';t.textContent=d.pct+'%';
s.innerHTML=d.steps.map(x=>`<p>${x[1]==100?'✅':x[1]>0?'⏳':'⬜'} ${x[0]} <small>${x[1]}%</small></p>`).join('');l.textContent=d.tail;n.textContent='atualizado '+d.now}
r();setInterval(r,3000)</script>"""
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        if s.path=="/s": b=json.dumps(status()).encode();c="application/json"
        else: b=HTML.encode();c="text/html; charset=utf-8"
        s.send_response(200);s.send_header("Content-Type",c);s.end_headers();s.wfile.write(b)
    def log_message(*a):pass
http.server.HTTPServer(("127.0.0.1",8765),H).serve_forever()
