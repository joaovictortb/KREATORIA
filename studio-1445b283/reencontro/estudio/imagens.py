"""Etapa IMAGENS: SDXL, uma imagem por cena e formato.
Uso: python -m estudio.imagens <serie> <parte> [--formatos v,h] [--cenas 1,3]

- Prompt rico por cena (cenas_pN.json). IP-Adapter de rosto só se alguma cena tiver ip > 0.
- Seed própria por cena: imagens diferentes entre si.
- Candidatos: N versões por cena (serie.json "candidatos" ou --candidatos) em pN/img/candidatos/cenaXX_f_cK.png.
  A revisão escolhe a melhor (python -m estudio aprovar ... --escolha 3=2); a escolhida vira pN/img/cenaXX_f.png.
- Registro pN/img/registro.json: guarda o hash do prompt de cada imagem; mudou o prompt, a imagem é refeita.
"""
import argparse, hashlib, json, os, shutil, time

from .esbocos import esboco
from .gpu import trava_gpu
from .serie import Serie

ESTILO = "epic biblical oil painting, cinematic composition"
FECHO = "dramatic light, highly detailed"
NEG = ("deformed, extra limbs, extra fingers, fused fingers, bad hands, crooked eyes, blurry, lowres, text, "
       "watermark, logo, cartoon, anime, modern clothes, duplicate person, gore, blood, "
       "studio portrait, plain backdrop, studio lighting, photograph")
FMT = {"v": (832, 1216), "h": (1216, 832)}
MODELOS = {  # serie.json "modelo_imagem"
    "sdxl_base": "D:/models/sd_xl_base_1.0.safetensors",
    "juggernaut_xl_v9": "D:/models/juggernaut_xl_v9.safetensors",   # RunDiffusion, CreativeML OpenRAIL-M (uso comercial permitido)
}
IP_ADAPTER = r"D:\models\ip-adapter"
REFINO = False  # passada em 1,25x trava a placa de 8 GB (testado 10/12: >20 min por imagem). Juggernaut já dá detalhe.


def montar(c):
    prompt = f"{ESTILO}, {c['prompt']}, {FECHO}"
    neg = NEG + (", " + c["neg"] if c.get("neg") else "")
    return prompt, neg


def com_personagens(s, c):
    """Cena com "personagens": ["rute"] -> gatilho do LoRA no começo do prompt (muda o hash: a imagem é refeita com o rosto)."""
    pers = c.get("personagens") or []
    if not pers:
        return c
    falta = [p for p in pers if p not in s.personagens]
    if falta:
        raise SystemExit(f"personagens {falta} não estão em serie.json")
    gat = ", ".join(f"{s.personagens[p]['gatilho']} {s.personagens[p]['classe']}" for p in pers)
    return dict(c, prompt=f"{gat}, {c['prompt']}")


def lora_dir(s, nome):
    return os.path.join(s.pasta, "personagens", nome, "lora")


def assinatura(c, n, f, modelo):
    prompt, neg = montar(c)
    return hashlib.sha1(json.dumps([prompt, neg, c.get("ip", 0), c.get("seed"), c.get("guia"), n, f, REFINO, modelo]).encode()).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("serie"); ap.add_argument("parte", type=int)
    ap.add_argument("--formatos", default="v,h"); ap.add_argument("--cenas")
    ap.add_argument("--candidatos", type=int, help="versões por cena (padrão: serie.json)")
    ap.add_argument("--refinar", action="store_true", help="só a passada de nitidez nas escolhidas")
    a = ap.parse_args()
    s = Serie.abrir(a.serie)
    if a.refinar:
        return refinar(s, a.parte, a.formatos.split(","), {int(x) for x in a.cenas.split(",")} if a.cenas else None)
    pasta = os.path.join(s.parte(a.parte), "img"); cand = os.path.join(pasta, "candidatos")
    os.makedirs(cand, exist_ok=True)
    arq_reg = os.path.join(pasta, "registro.json")
    reg = json.load(open(arq_reg, encoding="utf-8")) if os.path.exists(arq_reg) else {}
    n_cand = a.candidatos or s.candidatos
    quais = {int(x) for x in a.cenas.split(",")} if a.cenas else None
    cenas = {n: com_personagens(s, c) for n, c in s.cenas(a.parte).items() if quais is None or n in quais}
    fila = [(n, c, f, k) for n, c in sorted(cenas.items()) for f in a.formatos.split(",") for k in range(1, n_cand + 1)
            if reg.get(f"cena{n:02d}_{f}_c{k}") != assinatura(c, n, f, s.modelo_imagem) + f":{k}"
            or not os.path.exists(os.path.join(cand, f"cena{n:02d}_{f}_c{k}.png"))]
    if fila:
        gerar(s, a.parte, fila, cand, reg, arq_reg)
    else:
        print("imagens: nada a fazer, todas em dia", flush=True)
    escolher_padrao(s, a.parte, cenas, a.formatos.split(","))


def gerar(s, parte, fila, cand, reg, arq_reg):
    with trava_gpu(f"imagens {s.slug} p{parte}"):
        import torch
        from diffusers import StableDiffusionXLPipeline, StableDiffusionXLImg2ImgPipeline
        from diffusers.utils import load_image
        import gc
        print(f"imagens: modelo {s.modelo_imagem}, {len(fila)} imagens", flush=True)
        # Duas passadas com pipelines independentes, um por vez na placa.
        # Nunca from_pipe + segundo enable_model_cpu_offload: os ganchos de offload
        # duplicados nos módulos compartilhados transbordam os 8 GB e travam (>20 min/imagem).
        texto = [x for x in fila if not x[1].get("guia")]
        guiadas = [x for x in fila if x[1].get("guia")]   # esboço de composição (estudio/esbocos.py)
        feitas = 0

        def salvar(img, n, c, f, k, t):
            nonlocal feitas
            feitas += 1
            img.save(os.path.join(cand, f"cena{n:02d}_{f}_c{k}.png"))
            reg[f"cena{n:02d}_{f}_c{k}"] = assinatura(c, n, f, s.modelo_imagem) + f":{k}"
            with open(arq_reg, "w", encoding="utf-8") as fh:   # grava a cada imagem: retomável
                json.dump(reg, fh, indent=1)
            print(f"imagem {feitas} de {len(fila)} pronta: cena {n} ({f}), candidato {k}, em {round(time.time() - t)} s", flush=True)

        def carregar(classe):
            p = classe.from_single_file(MODELOS[s.modelo_imagem], torch_dtype=torch.float16, use_safetensors=True)
            return p

        def preparar(p):
            p.enable_model_cpu_offload()   # sem attention_slicing: quebra os processadores do IP-Adapter
            p.vae.enable_tiling()
            p.set_progress_bar_config(disable=True)
            return p

        def semente(n, c, k):
            return c.get("seed", 7000 + n * 101) + (k - 1) * 7919   # cada candidato com seed própria

        def avisar_tokens(p, n, prompt):
            if len(p.tokenizer(prompt).input_ids) > 77:
                print(f"AVISO cena {n}: prompt passa de 77 tokens, o fim será ignorado", flush=True)

        if texto:
            pipe = carregar(StableDiffusionXLPipeline)
            usa_ip = any(c.get("ip", 0) > 0 for _, c, _, _ in texto)
            if usa_ip:
                pipe.load_ip_adapter(IP_ADAPTER, subfolder="sdxl_models", weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors",
                                     image_encoder_folder="models/image_encoder")
                ref = load_image(os.path.join(s.pasta, "ref", "referencia.png"))
            loras = sorted({p for _, c, _, _ in texto for p in c.get("personagens") or []})
            for nome in loras:   # rosto fixo por personagem (estudio/personagem.py)
                pipe.load_lora_weights(lora_dir(s, nome), adapter_name=nome)
            preparar(pipe)
            for n, c, f, k in texto:
                if loras:
                    pers = c.get("personagens") or []
                    if pers:
                        pipe.enable_lora(); pipe.set_adapters(pers, [c.get("peso_lora", 0.9)] * len(pers))
                    else:
                        pipe.disable_lora()
                prompt, neg = montar(c)
                avisar_tokens(pipe, n, prompt)
                extra = {}
                if usa_ip:
                    pipe.set_ip_adapter_scale(c.get("ip", 0)); extra["ip_adapter_image"] = [ref]
                w, h = FMT[f]; t = time.time()
                img = pipe(prompt=prompt, negative_prompt=neg, width=w, height=h, num_inference_steps=36, guidance_scale=6.0,
                           generator=torch.Generator("cpu").manual_seed(semente(n, c, k)), **extra).images[0]
                salvar(img, n, c, f, k, t)
            del pipe
            gc.collect(); torch.cuda.empty_cache()

        if guiadas:
            guiado = preparar(carregar(StableDiffusionXLImg2ImgPipeline))
            for n, c, f, k in guiadas:
                prompt, neg = montar(c)
                avisar_tokens(guiado, n, prompt)
                w, h = FMT[f]; t = time.time()
                img = guiado(prompt=prompt, negative_prompt=neg, image=esboco(c["guia"], w, h), strength=c["guia"].get("forca", 0.9),
                             num_inference_steps=40, guidance_scale=6.5,
                             generator=torch.Generator("cpu").manual_seed(semente(n, c, k))).images[0]
                salvar(img, n, c, f, k, t)
            del guiado
            gc.collect(); torch.cuda.empty_cache()


def refinar(s, parte, formatos, cenas=None):
    """Passada de nitidez nas imagens ESCOLHIDAS: sobe 1,3x (Lanczos) e redesenha leve (img2img, força 0,3).
    Afia rosto, mãos e tecido sem mudar a composição aprovada. Original fica em cenaXX_f_base.png.
    Ligada por série: serie.json "nitidez": true."""
    from PIL import Image
    pasta = os.path.join(s.parte(parte), "img")
    todas = s.cenas(parte)
    fila = []
    for n, c in sorted(todas.items()):
        if cenas and n not in cenas:
            continue
        for f in formatos:
            arq, base = os.path.join(pasta, f"cena{n:02d}_{f}.png"), os.path.join(pasta, f"cena{n:02d}_{f}_base.png")
            if not os.path.exists(arq):
                continue
            # já refinada a partir da escolhida atual? (a escolha copia o candidato por cima de cenaXX_f.png)
            if os.path.exists(base) and Image.open(arq).size != FMT[f]:
                continue
            fila.append((n, c, f, arq, base))
    if not fila:
        print("nitidez: nada a fazer", flush=True); return
    with trava_gpu(f"nitidez {s.slug} p{parte}"):
        import gc, torch
        from diffusers import StableDiffusionXLImg2ImgPipeline
        pipe = StableDiffusionXLImg2ImgPipeline.from_single_file(MODELOS[s.modelo_imagem], torch_dtype=torch.float16, use_safetensors=True)
        pipe.enable_model_cpu_offload(); pipe.vae.enable_tiling(); pipe.set_progress_bar_config(disable=True)
        for i, (n, c, f, arq, base) in enumerate(fila, 1):
            t = time.time()
            orig = Image.open(arq).convert("RGB")
            orig.save(base)
            w, h = (round(x * 1.3 / 8) * 8 for x in orig.size)
            prompt, neg = montar(c)
            img = pipe(prompt=prompt + ", sharp focus, intricate detail, detailed skin texture, detailed fabric",
                       negative_prompt=neg, image=orig.resize((w, h), Image.LANCZOS), strength=0.3,
                       num_inference_steps=30, guidance_scale=5.5,
                       generator=torch.Generator("cpu").manual_seed(c.get("seed", 7000 + n * 101))).images[0]
            img.save(arq)
            print(f"nitidez {i} de {len(fila)}: cena {n} ({f}) {w}x{h} em {round(time.time() - t)} s", flush=True)
        del pipe
        gc.collect(); torch.cuda.empty_cache()


def arq_escolha(s, parte):
    return os.path.join(s.parte(parte), "img", "escolha.json")


def escolher_padrao(s, parte, cenas, formatos):
    """Até a revisão escolher, a imagem da cena é o candidato 1 (ou o já escolhido)."""
    esc = json.load(open(arq_escolha(s, parte), encoding="utf-8")) if os.path.exists(arq_escolha(s, parte)) else {}
    pasta = os.path.join(s.parte(parte), "img")
    for n in cenas:
        for f in formatos:
            if os.path.exists(os.path.join(pasta, f"cena{n:02d}_{f}_base.png")):
                continue   # já escolhida e afiada (nitidez): não volta para o candidato cru ao retomar
            aplicar(s, parte, n, f, esc.get(f"{n:02d}", 1))


def aplicar(s, parte, n, f, k):
    pasta = os.path.join(s.parte(parte), "img")
    origem = os.path.join(pasta, "candidatos", f"cena{n:02d}_{f}_c{k}.png")
    if os.path.exists(origem):
        shutil.copyfile(origem, os.path.join(pasta, f"cena{n:02d}_{f}.png"))


def escolher(s, parte, escolhas):
    """escolhas = {cena: candidato}. Grava img/escolha.json e copia o candidato para cenaXX_{f}.png."""
    arq = arq_escolha(s, parte)
    esc = json.load(open(arq, encoding="utf-8")) if os.path.exists(arq) else {}
    for n, k in escolhas.items():
        esc[f"{n:02d}"] = k
        for f in FMT:
            aplicar(s, parte, n, f, k)
    json.dump(esc, open(arq, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
