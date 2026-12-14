"""Imagem de UM item do estúdio v2, com o prompt que o João aprovou (não mexe em série nenhuma).

Uso: python -m estudio.imagem_item <saida.png> --prompt "..." [--seed N] [--formato v|h] [--progresso arq.json]
     [--modelo juggernaut_xl_v9|sdxl_base|flux_schnell]

--progresso (opcional, F6b): a cada passo do denoising grava {passo, total, atualizado_em} no
arquivo, para o painel mostrar progresso real. Sem a opção, a geração é idêntica à de antes.

Mesma receita de modelo, dimensões e trava de GPU de estudio/imagens.py. Diferença: o prompt
é usado como está (os prompts do estúdio v2 já trazem o estilo), e o negativo não proíbe
"photograph", que conflita com cenas fotográficas.
"""
import argparse, gc, json, os, time

from .gpu import trava_gpu
from .flux_residente import FluxResidente
from .imagens import FMT, MODELOS

MODELO = "juggernaut_xl_v9"
NEG_ITEM = ("deformed, extra limbs, extra fingers, fused fingers, bad hands, crooked eyes, blurry, lowres, "
            "text, watermark, logo, cartoon, anime, duplicate person, gore, blood, modern clothes")
PASSOS = 36
ESCALA = 6.0
FLUX = "flux_schnell"  # Flux.1 schnell (Apache 2.0): receita em estudio/flux_residente.py
MODELOS_ITEM = sorted([*MODELOS, FLUX])


def escrever_progresso(caminho, passo, total):
    """Grava o passo atual de forma atômica (o painel pode ler a qualquer momento).
    Falha de escrita não derruba a geração: progresso é só informação."""
    tmp = f"{caminho}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as arq:
            json.dump({"passo": passo, "total": total, "atualizado_em": time.time()}, arq)
        os.replace(tmp, caminho)
    except OSError:
        pass


def _callback_progresso(caminho, total):
    def ao_fim_do_passo(pipe, passo, timestep, kwargs):
        escrever_progresso(caminho, passo + 1, total)
        return kwargs
    return ao_fim_do_passo


def _embeddings_longos(pipe, prompt, negativo):
    """SDXL lê só ~77 tokens por codificador e cortava o fim do prompt. O compel divide o texto em blocos
    e junta os embeddings: o detalhe inteiro chega à imagem."""
    from compel import Compel, ReturnedEmbeddingsType
    comp = Compel(tokenizer=[pipe.tokenizer, pipe.tokenizer_2], text_encoder=[pipe.text_encoder, pipe.text_encoder_2],
                  returned_embeddings_type=ReturnedEmbeddingsType.PENULTIMATE_HIDDEN_STATES_NON_NORMALIZED,
                  requires_pooled=[False, True], device="cuda")
    cond, pooled = comp([prompt, negativo])
    return cond[0:1], pooled[0:1], cond[1:2], pooled[1:2]


def _gerar_flux(prompt, saida, seed, formato, progresso):
    """Uma imagem avulsa: carrega, gera e descarrega. O painel usa o processo residente (estudio.flux_residente)."""
    flux = FluxResidente()
    try:
        segundos = flux.gerar(prompt, saida, seed, formato, progresso)
        print(f"imagem pronta em {round(segundos)} s: {saida}", flush=True)
    finally:
        flux.descarregar()


def gerar(prompt, saida, seed, formato="v", progresso=None, modelo=MODELO):
    if modelo == FLUX:
        with trava_gpu(f"imagem-item flux {os.path.basename(saida)}"):
            return _gerar_flux(prompt, saida, seed, formato, progresso)
    with trava_gpu(f"imagem-item {os.path.basename(saida)}"):
        import torch
        from diffusers import StableDiffusionXLPipeline
        t0 = time.time()
        pipe = StableDiffusionXLPipeline.from_single_file(MODELOS[modelo], torch_dtype=torch.float16,
                                                          use_safetensors=True)
        pipe.enable_model_cpu_offload()
        pipe.vae.enable_tiling()
        pipe.set_progress_bar_config(disable=True)
        w, h = FMT[formato]
        extra = {}
        if progresso:
            escrever_progresso(progresso, 0, PASSOS)
            extra["callback_on_step_end"] = _callback_progresso(progresso, PASSOS)
        emb, pooled, neg_emb, neg_pooled = _embeddings_longos(pipe, prompt, NEG_ITEM)
        img = pipe(prompt_embeds=emb, pooled_prompt_embeds=pooled, negative_prompt_embeds=neg_emb,
                   negative_pooled_prompt_embeds=neg_pooled, width=w, height=h, num_inference_steps=PASSOS,
                   guidance_scale=ESCALA, generator=torch.Generator("cpu").manual_seed(seed), **extra).images[0]
        os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
        img.save(saida)
        print(f"imagem pronta em {round(time.time() - t0)} s: {saida}", flush=True)
        del pipe
        gc.collect()
        torch.cuda.empty_cache()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("saida")
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--seed", type=int, default=7001)
    ap.add_argument("--formato", default="v", choices=sorted(FMT))
    ap.add_argument("--progresso", default=None, help="arquivo JSON com o passo atual (opcional)")
    ap.add_argument("--modelo", default=MODELO, choices=MODELOS_ITEM, help="modelo de imagem")
    a = ap.parse_args(argv)
    prompt = a.prompt.strip()
    if not prompt:
        raise SystemExit("prompt vazio")
    gerar(prompt, a.saida, a.seed, a.formato, progresso=a.progresso, modelo=a.modelo)


if __name__ == "__main__":
    main()
