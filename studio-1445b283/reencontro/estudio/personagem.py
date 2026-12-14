"""Mesmo rosto em todas as cenas: LoRA SDXL por personagem.

    python -m estudio.personagem retrato <serie> <nome>            # 6 rostos candidatos -> folha
    python -m estudio.personagem retrato <serie> <nome> --escolha 3 # o 3 vira o rosto oficial (ref.png)
    python -m estudio.personagem dataset <serie> <nome>            # 24 imagens do rosto oficial, variadas -> folha
    python -m estudio.personagem treinar <serie> <nome> [--passos 1200]
    python -m estudio.personagem teste <serie> <nome>              # 6 cenas variadas com o LoRA -> folha

serie.json:
    "personagens": {"rute": {"gatilho": "rtxrute", "classe": "young woman",
                             "ficha": "young Moabite woman, 25 years old, long dark hair, olive skin, brown eyes, red-earth linen veil"}}
Uso nas cenas (cenas_pN.json): "personagens": ["rute"]  -> imagens.py carrega o LoRA e põe o gatilho no prompt.
Arquivos: <serie>/personagens/<nome>/ (candidatos/, ref.png, dataset/, lora/, folhas .jpg).

Por que LoRA e não IP-Adapter nas cenas: o IP-Adapter de rosto puxa toda cena para "retrato do mesmo homem" (10/12).
Aqui o IP-Adapter só monta o material de treino; nas cenas entra o LoRA, que guarda o rosto sem prender o enquadramento.
"""
import argparse, gc, json, os, random, time

from PIL import Image, ImageDraw, ImageFont

from .gpu import trava_gpu
from .imagens import ESTILO, FECHO, IP_ADAPTER, MODELOS, NEG
from .serie import Serie

RES_TREINO = (704, 1024)   # largura x altura (múltiplos de 64). 1024x1024 não cabe nos 8 GB com o UNet em fp16.

VARIACOES = [   # (enquadramento + pose + emoção + lugar, escala do IP-Adapter)
    ("close-up portrait, facing camera, gentle smile, soft daylight, plain stone wall behind", 0.7),
    ("close-up portrait, three-quarter view, looking left, serene, warm evening light", 0.7),
    ("close-up, profile view facing right, thoughtful, golden hour light", 0.65),
    ("close-up, tears on cheeks, sorrowful expression, dim oil lamp light, night", 0.7),
    ("close-up, laughing joyfully, bright morning sun, village background", 0.7),
    ("close-up, eyes closed, praying with hands together, candle light", 0.7),
    ("close-up, surprised expression, eyes wide, daylight", 0.7),
    ("close-up, worried expression, looking down, overcast light", 0.7),
    ("medium shot, standing in a barley field, holding a bundle of grain, daylight", 0.6),
    ("medium shot, sitting on a stone bench inside a humble house, talking, lamp light", 0.6),
    ("medium shot, walking on a dusty road, three-quarter view, afternoon sun", 0.55),
    ("medium shot, kneeling and gleaning grain from the ground, looking up", 0.55),
    ("medium shot, carrying a clay water jar on the shoulder, by a well, morning", 0.55),
    ("medium shot, hugging an older woman, emotional, evening light", 0.55),
    ("medium shot, looking over the shoulder, back partly turned, sunset", 0.55),
    ("medium shot, seated by a fire at night, face lit by flames", 0.6),
    ("full body, walking along a path between hills, wind in the clothes", 0.5),
    ("full body, standing at a village gate, crowd behind out of focus", 0.5),
    ("full body, sitting on the ground resting, under an olive tree", 0.5),
    ("full body, arms raised in joy, open field, blue sky", 0.5),
    ("close-up, low angle, looking up at the sky, hopeful, morning light", 0.65),
    ("close-up, high angle, looking down at the camera, calm, soft shadow", 0.65),
    ("close-up, half of the face in shadow, dramatic side light, night", 0.65),
    ("close-up, smiling with eyes, veil moved by the wind, outdoor daylight", 0.7),
]
CENAS_TESTE = [
    "medium shot, walking in a barley field at sunset",
    "close-up, crying with joy, oil lamp light at night",
    "full body, standing at the door of a stone house, morning",
    "close-up, profile view, praying, candle light",
    "medium shot, sitting by a well talking, daylight",
    "full body, walking on a dusty road with a bundle on the back",
]


# ---------- configuração ----------
class Pers:
    def __init__(self, s, nome):
        cfg = s.personagens.get(nome)
        if not cfg:
            raise SystemExit(f"personagem '{nome}' não está em serie.json \"personagens\"")
        self.nome, self.gatilho, self.classe, self.ficha = nome, cfg["gatilho"], cfg["classe"], cfg["ficha"]
        self.pasta = os.path.join(s.pasta, "personagens", nome)
        for sub in ("candidatos", "dataset", "lora", "teste"):
            os.makedirs(os.path.join(self.pasta, sub), exist_ok=True)
        self.ref = os.path.join(self.pasta, "ref.png")
        self.lora = os.path.join(self.pasta, "lora")

    def legenda(self, variacao):
        return f"{self.gatilho} {self.classe}, {variacao}"


def folha(imagens, legendas, saida, colunas=6, larg=260):
    """Folha de contato para revisão (o @revisor ou eu olhamos antes de seguir)."""
    ims = [Image.open(p).convert("RGB") for p in imagens]
    alt = int(larg * ims[0].height / ims[0].width)
    linhas = (len(ims) + colunas - 1) // colunas
    f = Image.new("RGB", (colunas * larg, linhas * (alt + 26)), (20, 20, 20))
    d = ImageDraw.Draw(f); fonte = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 16)
    for i, (im, leg) in enumerate(zip(ims, legendas)):
        x, y = (i % colunas) * larg, (i // colunas) * (alt + 26)
        f.paste(im.resize((larg, alt)), (x, y + 26))
        d.text((x + 6, y + 4), leg[:30], font=fonte, fill=(255, 220, 120))
    f.save(saida, quality=88)
    print("folha:", saida, flush=True)


def _pipe(s, ip=False):
    import torch
    from diffusers import StableDiffusionXLPipeline
    p = StableDiffusionXLPipeline.from_single_file(MODELOS[s.modelo_imagem], torch_dtype=torch.float16, use_safetensors=True)
    if ip:
        p.load_ip_adapter(IP_ADAPTER, subfolder="sdxl_models", weight_name="ip-adapter-plus-face_sdxl_vit-h.safetensors",
                          image_encoder_folder="models/image_encoder")
    p.enable_model_cpu_offload(); p.vae.enable_tiling(); p.set_progress_bar_config(disable=True)
    return p


def _gerar(p, prompt, seed, w=832, h=1216, **extra):
    import torch
    return p(prompt=f"{ESTILO}, {prompt}, {FECHO}", negative_prompt=NEG + ", duplicate person, two faces",
             width=w, height=h, num_inference_steps=34, guidance_scale=6.0,
             generator=torch.Generator("cpu").manual_seed(seed), **extra).images[0]


# ---------- etapas ----------
def retrato(s, pe, escolha=None):
    cand = [os.path.join(pe.pasta, "candidatos", f"rosto_{k}.png") for k in range(1, 7)]
    if escolha:
        Image.open(cand[escolha - 1]).save(pe.ref)
        print("rosto oficial:", pe.ref, flush=True); return
    with trava_gpu(f"retrato {s.slug} {pe.nome}"):
        p = _pipe(s)
        for k, arq in enumerate(cand, 1):
            t = time.time()
            _gerar(p, f"close-up portrait of a {pe.ficha}, face clearly visible, looking at the camera, soft natural light", 900 + k * 37).save(arq)
            print(f"rosto {k} de 6 em {round(time.time() - t)} s", flush=True)
    folha(cand, [f"rosto {k}" for k in range(1, 7)], os.path.join(pe.pasta, "folha_rostos.jpg"), colunas=6)


def dataset(s, pe):
    if not os.path.exists(pe.ref):
        raise SystemExit("falta o rosto oficial: rode 'retrato' e depois 'retrato --escolha N'")
    from diffusers.utils import load_image
    ref = load_image(pe.ref)
    arqs = []
    with trava_gpu(f"dataset {s.slug} {pe.nome}"):
        p = _pipe(s, ip=True)
        for i, (var, escala) in enumerate(VARIACOES, 1):
            arq = os.path.join(pe.pasta, "dataset", f"{i:02d}.png"); arqs.append(arq)
            if os.path.exists(arq):
                continue
            p.set_ip_adapter_scale(escala); t = time.time()
            _gerar(p, f"{pe.ficha}, {var}", 3000 + i * 53, ip_adapter_image=[ref]).save(arq)
            open(arq[:-4] + ".txt", "w", encoding="utf-8").write(pe.legenda(var))
            print(f"dataset {i} de {len(VARIACOES)} em {round(time.time() - t)} s", flush=True)
    folha(arqs, [v[:28] for v, _ in VARIACOES], os.path.join(pe.pasta, "folha_dataset.jpg"))


def treinar(s, pe, passos=1200, lr=1e-4, rank=16):
    """LoRA no UNet (atenção). Latentes e textos calculados antes; na placa fica só o UNet fp16 + LoRA."""
    import torch, torch.nn.functional as F
    from diffusers import DDPMScheduler, StableDiffusionXLPipeline
    from diffusers.utils import convert_state_dict_to_diffusers
    from peft import LoraConfig
    from peft.utils import get_peft_model_state_dict

    itens = sorted(f for f in os.listdir(os.path.join(pe.pasta, "dataset")) if f.endswith(".png"))
    if len(itens) < 12:
        raise SystemExit(f"dataset com {len(itens)} imagens; precisa de 12 ou mais (rode 'dataset')")
    W, H = RES_TREINO
    with trava_gpu(f"treino LoRA {s.slug} {pe.nome}", vram_mb=7000):
        pipe = StableDiffusionXLPipeline.from_single_file(MODELOS[s.modelo_imagem], torch_dtype=torch.float16, use_safetensors=True)
        sched = DDPMScheduler.from_config(pipe.scheduler.config)
        # 1) textos e latentes (codificadores na placa um de cada vez, depois saem)
        pipe.text_encoder.to("cuda"); pipe.text_encoder_2.to("cuda")
        dados = []
        with torch.no_grad():
            for f in itens:
                leg = open(os.path.join(pe.pasta, "dataset", f[:-4] + ".txt"), encoding="utf-8").read().strip()
                pe_, _, pool, _ = pipe.encode_prompt(leg, device="cuda", do_classifier_free_guidance=False)
                dados.append({"arq": f, "emb": pe_.cpu(), "pool": pool.cpu()})
        pipe.text_encoder.to("cpu"); pipe.text_encoder_2.to("cpu"); torch.cuda.empty_cache()
        vae = pipe.vae.to("cuda", dtype=torch.float32)
        with torch.no_grad():
            for d in dados:
                im = Image.open(os.path.join(pe.pasta, "dataset", d["arq"])).convert("RGB").resize((W, H), Image.LANCZOS)
                x = torch.from_numpy(__import__("numpy").array(im)).permute(2, 0, 1)[None].float().div(127.5).sub(1).cuda()
                d["lat"] = (vae.encode(x).latent_dist.sample() * vae.config.scaling_factor).half().cpu()
        vae.to("cpu"); del vae; torch.cuda.empty_cache()
        tempo = torch.tensor([[H, W, 0, 0, H, W]], dtype=torch.float16, device="cuda")

        # 2) UNet congelado + LoRA treinável
        unet = pipe.unet.to("cuda"); unet.requires_grad_(False); unet.enable_gradient_checkpointing()
        unet.add_adapter(LoraConfig(r=rank, lora_alpha=rank, init_lora_weights="gaussian",
                                    target_modules=["to_k", "to_q", "to_v", "to_out.0"]))
        treino = [p_ for p_ in unet.parameters() if p_.requires_grad]
        for p_ in treino:
            p_.data = p_.data.float()
        opt = torch.optim.AdamW(treino, lr=lr, weight_decay=1e-2)
        escala = torch.amp.GradScaler("cuda")
        print(f"treino: {len(dados)} imagens, {passos} passos, {sum(p_.numel() for p_ in treino) / 1e6:.1f} M parâmetros", flush=True)
        t0 = time.time(); media = None; rnd = random.Random(1)
        for passo in range(1, passos + 1):
            d = rnd.choice(dados)
            lat = d["lat"].cuda().float()
            ruido = torch.randn_like(lat) + 0.03 * torch.randn(1, lat.shape[1], 1, 1, device="cuda")   # offset: contraste melhor
            ts = torch.randint(0, sched.config.num_train_timesteps, (1,), device="cuda")
            com_ruido = sched.add_noise(lat, ruido, ts)
            with torch.autocast("cuda", dtype=torch.float16):
                pred = unet(com_ruido.half(), ts, encoder_hidden_states=d["emb"].cuda(),
                            added_cond_kwargs={"text_embeds": d["pool"].cuda(), "time_ids": tempo}).sample
            perda = F.mse_loss(pred.float(), ruido)
            escala.scale(perda).backward(); escala.step(opt); escala.update(); opt.zero_grad(set_to_none=True)
            media = perda.item() if media is None else 0.98 * media + 0.02 * perda.item()
            if passo % 50 == 0:
                gasto = time.time() - t0
                print(f"passo {passo} de {passos}  perda {media:.4f}  {gasto / passo:.2f} s/passo  "
                      f"falta ~{round(gasto / passo * (passos - passo) / 60)} min  placa {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)
        camadas = convert_state_dict_to_diffusers(get_peft_model_state_dict(unet))
        StableDiffusionXLPipeline.save_lora_weights(pe.lora, unet_lora_layers=camadas)
        json.dump({"passos": passos, "lr": lr, "rank": rank, "res": RES_TREINO, "imagens": len(dados), "quando": time.strftime("%Y-%m-%d %H:%M")},
                  open(os.path.join(pe.lora, "treino.json"), "w"), indent=1)
        print("LoRA salvo em", pe.lora, flush=True)


def teste(s, pe, peso=0.9):
    arqs = []
    with trava_gpu(f"teste LoRA {s.slug} {pe.nome}"):
        p = _pipe(s)
        p.load_lora_weights(pe.lora, adapter_name=pe.nome); p.set_adapters([pe.nome], [peso])
        for i, cena in enumerate(CENAS_TESTE, 1):
            arq = os.path.join(pe.pasta, "teste", f"{i:02d}.png"); arqs.append(arq)
            _gerar(p, f"{pe.gatilho} {pe.classe}, {pe.ficha}, {cena}", 5000 + i * 71).save(arq)
            print(f"teste {i} de {len(CENAS_TESTE)}", flush=True)
    folha(arqs, [c[:28] for c in CENAS_TESTE], os.path.join(pe.pasta, "folha_teste.jpg"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("etapa", choices=["retrato", "dataset", "treinar", "teste"])
    ap.add_argument("serie"); ap.add_argument("nome")
    ap.add_argument("--escolha", type=int); ap.add_argument("--passos", type=int, default=1200)
    a = ap.parse_args()
    s = Serie.abrir(a.serie); pe = Pers(s, a.nome)
    if a.etapa == "retrato":
        retrato(s, pe, a.escolha)
    elif a.etapa == "dataset":
        dataset(s, pe)
    elif a.etapa == "treinar":
        treinar(s, pe, a.passos)
    else:
        teste(s, pe)
    gc.collect()


if __name__ == "__main__":
    main()
