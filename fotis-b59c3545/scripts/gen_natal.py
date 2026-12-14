import os, sys, json, base64, urllib.request, urllib.error, time
K = os.environ["GOOGLE_AI_STUDIO_KEY"]
MODEL = "gemini-3.1-flash-image"
OUT = r"C:\Users\João\agentes\os-xilas\shared\natal-nerdao\assets"
STYLE = ("Photorealistic cinematic still, warm golden late-afternoon December light, "
         "Brazilian middle-class home, shallow depth of field, vertical 9:16 composition. "
         "Absolutely no text, no letters, no logos, no watermarks. ")
LUCAS = "Lucas: Brazilian boy, 10 years old, brown (morena) skin, short curly chestnut-brown hair, green t-shirt."
BIA = "Bia: Brazilian girl, 6 years old, light-brown skin, brown hair in a ponytail, lilac t-shirt."
PRIMA = "Cousin: Brazilian young woman about 20, dark hair, beige t-shirt."
MAE = "Mother: Brazilian woman about 38, wavy dark shoulder-length hair, warm smile, casual blouse."
PAI = "Father: Brazilian man about 40, short dark hair, light stubble, warm smile, plaid shirt."
CEN = "Setting: living room of a Brazilian home in December, wooden table near the sofa, small Christmas tree with fairy lights in the background. "

# name: (prompt, [reference names])
JOBS = [
 ("lucas_ref", STYLE+"Portrait, head and shoulders, looking at camera. "+LUCAS+" Simple warm-lit home background.", []),
 ("lucas_full", STYLE+"Full-body shot, standing, whole body visible head to shoes, same boy as reference. "+LUCAS, ["lucas_ref"]),
 ("bia_ref", STYLE+"Portrait, head and shoulders, looking at camera. "+BIA+" Simple warm-lit home background.", []),
 ("bia_full", STYLE+"Full-body shot, standing, whole body visible head to shoes, same girl as reference. "+BIA, ["bia_ref"]),
 ("prima_ref", STYLE+"Portrait, head and shoulders, looking at camera. "+PRIMA+" Simple warm-lit home background.", []),
 ("prima_full", STYLE+"Full-body shot, standing, whole body visible, same woman as reference. "+PRIMA, ["prima_ref"]),
 ("mae_ref", STYLE+"Portrait, head and shoulders, smiling, holding a new ceramic mug in her hands (plain, no text). "+MAE, []),
 ("pai_ref", STYLE+"Portrait, head and shoulders, smiling, holding a small flashlight that projects a bright circle of light on the ceiling above. "+PAI, []),
 ("cenario_tarde", STYLE+CEN+"Empty room, no people, late-afternoon golden light through window.", []),
 ("cenario_noite", STYLE+CEN+"Empty room, no people, Christmas night, the tree's fairy lights glowing warmly and lighting the room, dark windows.", ["cenario_tarde"]),
 ("cena1_a", STYLE+CEN+"Close shot of a shiny coin spinning on the wooden table, motion blur, warm light.", ["cenario_tarde"]),
 ("cena1_b", STYLE+CEN+"Medium shot of the two siblings at the wooden table with coins and an open notebook, same characters as references.", ["lucas_ref","bia_ref","cenario_tarde"]),
 ("cena2_a", STYLE+"Open notebook on a wooden table with three childlike colored-pencil drawings: a mug, a flashlight, a school pencil case; a purple pencil lies on it. Drawings contain no words.", []),
 ("cena2_b", STYLE+CEN+"Over-the-shoulder shot from behind the girl Bia (ponytail, lilac t-shirt) as she draws in the notebook with a purple pencil.", ["bia_ref","cenario_tarde"]),
 ("cena3_a", STYLE+CEN+"Lucas looking thoughtfully at a smartphone (screen not visible, facing away), coins on top of a notebook in front of him.", ["lucas_ref","cenario_tarde"]),
 ("cena3_b", STYLE+"Extreme close-up: a small child's hand pushing a coin to touch an older boy's hand on a wooden table, tender moment, warm light.", ["lucas_ref","bia_ref"]),
 ("cena4_a", STYLE+CEN+"Lucas, Bia and the cousin sitting together at the wooden table; the cousin holds a smartphone with its screen out of frame, no logo. Same characters as references.", ["lucas_ref","bia_ref","prima_ref","cenario_tarde"]),
 ("cena5_a", STYLE+CEN+"Christmas night, tree lights glowing. Bia opening a wrapped gift revealing a purple school pencil case, Lucas beside her pretending to be distracted; mother and father in the background smiling. Same characters as references.", ["bia_ref","lucas_ref","mae_ref","pai_ref","cenario_noite"]),
 ("cena5_b", STYLE+"Close-up of the two siblings Lucas and Bia smiling happily, blurred Christmas lights bokeh behind them, night. Same characters as references.", ["lucas_ref","bia_ref"]),
 ("obj_estojo", "Product photo of a purple school pencil case, centered, plain clean solid light-grey background, soft light, no text, no logo, 9:16.", []),
 ("obj_caneca", "Product photo of a plain ceramic mug, centered, plain clean solid light-grey background, soft light, no text, no logo, 9:16.", []),
 ("obj_lanterna", "Product photo of a small pocket flashlight, centered, plain clean solid light-grey background, soft light, no text, no logo, 9:16.", []),
 ("obj_moeda", "Product photo of a single shiny gold-silver coin with no inscriptions, centered, plain clean solid light-grey background, soft light, no text, no logo, 9:16.", []),
]

def gen(name, prompt, refs):
    path = os.path.join(OUT, name+".png")
    if os.path.exists(path): return "skip"
    parts = []
    for r in refs:
        with open(os.path.join(OUT, r+".png"), "rb") as f:
            parts.append({"inline_data":{"mime_type":"image/png","data":base64.b64encode(f.read()).decode()}})
    if refs: prompt += " Keep characters/setting identical to the reference images."
    parts.append({"text": prompt})
    body = {"contents":[{"parts":parts}],
            "generationConfig":{"responseModalities":["IMAGE"],"imageConfig":{"aspectRatio":"9:16"}}}
    req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps(body).encode(), headers={"Content-Type":"application/json","x-goog-api-key":K})
    for t in range(3):
        try:
            r = json.load(urllib.request.urlopen(req, timeout=180))
            for p in r["candidates"][0]["content"]["parts"]:
                d = p.get("inlineData") or p.get("inline_data")
                if d:
                    open(path,"wb").write(base64.b64decode(d["data"])); return "ok"
            return "noimage "+json.dumps(r)[:300]
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code in (429,500,503): time.sleep(10); continue
            return f"err {e.code} {msg}"
        except Exception as e:
            time.sleep(5)
    return "failed"

only = sys.argv[1:]
for n,p,r in JOBS:
    if only and n not in only: continue
    print(n, gen(n,p,r), flush=True)
