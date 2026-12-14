
import json,sys
V = sys.argv[1]=="v"
D=r"C:\Users\João\agentes\os-xilas\shared\frameforge-projects\jose-egito"
K = 1.45 if V else 1.0      # camera distance factor
S = 0.5 if V else 1.0       # horizontal spread factor
def x(p): return [round(p[0]*S,2),p[1],p[2]]
def cam(rig,target,dist,distTo=None,**kw):
    c={"rig":rig,"target":target,"dist":round(dist*K,1)}
    if distTo: c["distTo"]=round(distTo*K,1)
    c.update(kw); return c
def C(ref,pos,pose="stand",mood="neutral",rot=0,**kw):
    d={"ref":ref,"pos":x(pos),"rot":rot,"pose":pose,"mood":mood}; d.update(kw); return d
def ui_title(t,**kw): return {"type":"title","text":t,"y":13 if not V else 9,"size":64 if not V else 54,"from":0.6,"until":6}
def lt(t,sub,fr=1.5,un=12): return {"type":"lowerthird","text":t,"sub":sub,"from":fr,"until":un}
shots=[
 {"id":"s1","at":{"line":0},"env":{"type":"landscape"},"look":"golden-hour","focus":"jose",
  "cast":[C("jose",[0,0,0],"stand","wonder",anim={"sway":0.03})],"props":[{"type":"star","pos":x([-2.5,4,-4]),"scale":0.5},{"type":"star","pos":x([2.5,4.5,-5]),"scale":0.5},{"type":"sun","pos":x([3,5,-9])}],
  "fx":[{"type":"dust","count":25}],"ui":[ui_title("JOSÉ DO *EGITO*")],"camera":cam("push","jose.chest",8,5)},
 {"id":"s2","at":{"line":1},"env":{"type":"ancient"},"look":"warm-night","focus":"jose",
  "cast":[C("jaco",[-1.5,0,0],"talk","happy",rot=25),C("jose",[1.4,0,0],"stand","happy",rot=-25,extra=["cape"],extraColor="#d9822b")],"props":[{"type":"heart","pos":x([0,2.6,0]),"scale":0.5,"color":"#b5392b","anim":{"pulse":0.08}},{"type":"column","pos":x([-4,0,-3])},{"type":"column","pos":x([4,0,-3])}],
  "ui":[lt("Gênesis 37:3-4","Jacó amava José mais do que a todos os outros filhos",2.5,14)],"camera":cam("orbit",[0,1.3,0],6.5) if False else cam("push",[0,1.3,0],8,5.5)},
 {"id":"s3","at":{"line":2},"env":{"type":"landscape"},"look":"warm-night","focus":"jose",
  "cast":[C("jose",[0,0,0],"sleep","sleepy"),C("irmao1",[-3,0,-3],"arms-crossed","angry",rot=30),C("irmao2",[3,0,-3],"arms-crossed","angry",rot=-30)],"props":[{"type":"moon","pos":x([-3,5,-8])},{"type":"star","pos":x([3,4,-6]),"scale":0.5}],
  "fx":[{"type":"sparkles","count":30}],"camera":cam("crane","jose.chest",7)},
 {"id":"s4","at":{"line":3},"env":{"type":"landscape"},"look":"noir","focus":"jose",
  "cast":[C("jose",[0,0,0],"shock","scared"),C("irmao1",[-2.2,0,0.5],"push","angry",rot=70),C("irmao2",[2.2,0,0.5],"push","angry",rot=-70),C("mercador",[0.0,0,-5],"walk","neutral",rot=90)],"props":[{"type":"coin","pos":x([3.5,2,-1]),"scale":1,"anim":{"float":0.1}},{"type":"rock","pos":x([-3,0,-3])}],
  "camera":cam("push","jose.chest",8,5,shake=0.1)},
 {"id":"s5","at":{"line":4},"env":{"type":"room"},"look":"warm-night","focus":"jaco",
  "cast":[C("jaco",[0,0,0],"slump","sad",anim={"sway":0.02})],"props":[{"type":"lamp","kind":"floor","pos":x([2.5,0,-1])},{"type":"bench","pos":x([-2.5,0,-2])}],
  "fx":[{"type":"dust","count":20}],"camera":cam("push","jaco.chest",8,4.5)},
 {"id":"s6","at":{"line":5},"env":{"type":"ancient"},"look":"parchment","focus":"jose",
  "cast":[C("potifar",[-1.6,0,0],"talk","neutral",rot=25),C("jose",[1.4,0,0],"stand","determined",rot=-25)],"props":[{"type":"pyramid","pos":x([0,0,-12]),"scale":2},{"type":"column","pos":x([-4,0,-3])},{"type":"column","pos":x([4,0,-3])}],
  "ui":[lt("Gênesis 39:2","O Senhor estava com José",3,14)],"camera":cam("pan",[0,1.3,0],8)},
 {"id":"s7","at":{"line":6},"env":{"type":"tunnel"},"look":"noir","focus":"jose",
  "cast":[C("jose",[0,0,0],"sit","sad")],"props":[{"type":"padlock","pos":x([2,1.5,-1]),"scale":0.6},{"type":"box","pos":x([-2.5,0.4,-2]),"scale":0.8}],
  "fx":[{"type":"fog","n":8}],"camera":cam("pull","jose.chest",4,8)},
 {"id":"s8","at":{"line":7},"env":{"type":"ancient"},"look":"warm-night","focus":"farao",
  "cast":[C("farao",[0,0,0],"sleep","worried"),C("jose",[2.4,0,-1],"point-up","wonder",rot=-30)],"props":[{"type":"cloud","pos":x([-2,4.5,-3])},{"type":"sunrays","pos":x([0,5,-4])}],
  "fx":[{"type":"sparkles","count":30}],"camera":cam("crane",[0,1.2,0],8)},
 {"id":"s9","at":{"line":8},"env":{"type":"ancient"},"look":"golden-hour","focus":"jose",
  "cast":[C("jose",[0,0,0],"point","determined",extra=["cape"],extraColor="#c9a24a"),C("farao",[-2.4,0,-1],"stand","happy",rot=30)],"props":[{"type":"sun","pos":x([3,5,-9])},{"type":"column","pos":x([-4,0,-4])},{"type":"column","pos":x([4,0,-4])}],
  "fx":[{"type":"embers","count":20}],"ui":[lt("Gênesis 41","José, governador do Egito",3,14)],"camera":cam("orbit",[0,1.3,0],7) if False else cam("push",[0,1.3,0],8,5.5)},
 {"id":"s10","at":{"line":9},"env":{"type":"ancient"},"look":"parchment","focus":"jose",
  "cast":[C("jose",[0,0,-1],"stand","blank",extra=["cape"],extraColor="#c9a24a"),C("irmao1",[-2,0,1.2],"slump","worried",rot=20),C("irmao2",[2,0,1.2],"slump","worried",rot=-20)],"props":[{"type":"column","pos":x([-4,0,-3])},{"type":"column","pos":x([4,0,-3])}],
  "camera":cam("push",[0,1.2,0],9,6.5)},
 {"id":"s11","at":{"line":10},"env":{"type":"ancient"},"look":"golden-hour","focus":"jose",
  "cast":[C("jose",[-1.2,0,0],"reach","sad",rot=60,extra=["cape"],extraColor="#c9a24a"),C("irmao1",[1.2,0,0],"shock","shock",rot=-60)],"props":[{"type":"heart","pos":x([0,2.6,0]),"scale":0.5,"color":"#b5392b","anim":{"pulse":0.08}}],
  "fx":[{"type":"sparkles","count":40}],"ui":[lt("Gênesis 45:4-5","Deus me enviou diante de vós, para conservação da vida",3,16)],"camera":cam("push",[0,1.3,0],7,4.5)},
 {"id":"s12","at":{"line":11},"env":{"type":"landscape"},"look":"golden-hour","focus":"jose",
  "cast":[C("jose",[0,0,0],"talk","happy",extra=["cape"],extraColor="#c9a24a"),C("irmao1",[-2.4,0,0.5],"stand","sad",rot=40),C("irmao2",[2.4,0,0.5],"stand","sad",rot=-40)],"props":[{"type":"sun","pos":x([0,5,-10])}],
  "fx":[{"type":"godrays"},{"type":"sparkles","count":30}],"ui":[lt("Gênesis 50:20","Deus o tornou em bem",8,22)],"camera":cam("crane","jose.chest",8)},
 {"id":"s13","at":{"line":12},"env":{"type":"landscape"},"look":"golden-hour","focus":"jose",
  "cast":[C("jose",[0,0,0],"talk","wonder",extra=["cape"],extraColor="#c9a24a")],"props":[{"type":"sun","pos":x([2,4,-8])}],
  "fx":[{"type":"sparkles","count":30}],"ui":[{"type":"callout","text":"Que injustiça virou bem na sua vida?","y":14 if not V else 10,"from":1}],"camera":cam("pull","jose.chest",5,8)},
]
sb={"meta":{"title":"José do Egito","look":"parchment","fps":24,"quality":"standard","captions":{}},
 "cast":{"jose":{"preset":"worker","height":1.72,"color":"#c0562e"},"jaco":{"preset":"elder","height":1.8,"color":"#8a6a45","extra":["beard"]},
  "irmao1":{"preset":"worker","height":1.78,"color":"#3d5a6b"},"irmao2":{"preset":"worker","height":1.8,"color":"#5a6b3d"},
  "potifar":{"preset":"king","height":1.85,"color":"#6b3d5a"},"farao":{"preset":"pharaoh","height":1.85},"mercador":{"preset":"explorer","height":1.75,"color":"#7a5a2a"}},
 "shots":shots}
if V: sb["meta"]["width"]=1080; sb["meta"]["height"]=1920
json.dump(sb,open(D+(r"\sb_v.json" if V else r"\sb_h.json"),"w",encoding="utf8"),ensure_ascii=False,indent=1)
print("ok",len(shots))
