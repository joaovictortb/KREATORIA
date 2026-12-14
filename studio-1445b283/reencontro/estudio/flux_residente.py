"""Flux.1 schnell com os modelos carregados entre imagens.

Uso como processo residente (o painel abre e conversa por linhas JSON):
    python -m estudio.flux_residente
    entrada (stdin), uma linha por pedido: {"prompt", "saida", "seed", "formato", "progresso"}
    saída (stdout), uma linha por pedido:  {"ok": true, "saida", "segundos"} ou {"ok": false, "erro"}
    Fim da entrada (stdin fechado) = descarrega tudo e sai. Logs vão para stderr.

Memória: T5 (~9,5 GB) e transformer GGUF (~6,5 GB) ficam na RAM; na placa só o VAE e um bloco do
transformer por vez (offload por bloco, ~1,1 GB). A trava de GPU é pega só durante cada geração.
"""
import gc, json, os, sys, time

from .gpu import trava_gpu
from .imagens import FMT

FLUX_PASTA = r"D:\models\flux-schnell"
FLUX_GGUF = os.path.join(FLUX_PASTA, "transformer_gguf", "flux1-schnell-Q4_K_S.gguf")
FLUX_PASSOS = 4  # schnell foi destilado para 1 a 4 passos, sem guidance


def _log(msg):
    print(f"[flux] {msg}", file=sys.stderr, flush=True)


def _escrever_progresso(caminho, passo, total):
    tmp = f"{caminho}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as arq:
            json.dump({"passo": passo, "total": total, "atualizado_em": time.time()}, arq)
        os.replace(tmp, caminho)
    except OSError:
        pass


class FluxResidente:
    def __init__(self):
        self.texto = None  # pipeline só com os codificadores de texto (CPU)
        self.pipe = None  # pipeline com transformer GGUF (offload por bloco) + VAE na GPU

    def carregar(self):
        if self.pipe is not None:
            return
        import torch
        from diffusers import FluxPipeline, FluxTransformer2DModel, GGUFQuantizationConfig
        t0 = time.time()
        from diffusers.hooks import apply_group_offloading
        # O T5 (~9,5 GB) não cabe na placa de 8 GB, e na CPU levava ~106 s por prompt (medido 12/12).
        # Camada a camada na GPU (leaf_level + stream): ~2,6 a 4 s por prompt, ~0,5 GB de VRAM (testado 12/12).
        # block_level no T5 derruba o processo (segmentation fault). Sem low_cpu_mem_usage, o stream fixa os
        # 9,5 GB do T5 na RAM e, somado ao transformer, o Windows recusa ("CUDA error: out of memory").
        self.texto = FluxPipeline.from_pretrained(FLUX_PASTA, transformer=None, vae=None, torch_dtype=torch.bfloat16)
        self.texto.text_encoder.to("cuda")  # CLIP: 235 MB
        apply_group_offloading(self.texto.text_encoder_2, onload_device=torch.device("cuda"),
                               offload_device=torch.device("cpu"), offload_type="leaf_level", use_stream=True,
                               low_cpu_mem_usage=True)
        transformer = FluxTransformer2DModel.from_single_file(
            FLUX_GGUF, quantization_config=GGUFQuantizationConfig(compute_dtype=torch.bfloat16),
            torch_dtype=torch.bfloat16, config=FLUX_PASTA, subfolder="transformer")
        pipe = FluxPipeline.from_pretrained(FLUX_PASTA, transformer=transformer, text_encoder=None,
                                            text_encoder_2=None, tokenizer=None, tokenizer_2=None,
                                            torch_dtype=torch.bfloat16)
        # Transformer inteiro + ativações estoura 8 GB e o Windows cai na RAM compartilhada (181 s por passo).
        # Bloco a bloco com stream: ~3,6 s por passo em 832x1216.
        transformer.enable_group_offload(onload_device=torch.device("cuda"), offload_device=torch.device("cpu"),
                                         offload_type="block_level", num_blocks_per_group=1, use_stream=True)
        pipe.vae.to("cuda")
        pipe.vae.enable_tiling()
        pipe.set_progress_bar_config(disable=True)
        self.pipe = pipe
        _log(f"modelos carregados em {round(time.time() - t0)} s")

    def gerar(self, prompt, saida, seed, formato="v", progresso=None):
        import torch
        self.carregar()
        t0 = time.time()
        with torch.no_grad():
            emb, pooled, _ = self.texto.encode_prompt(prompt=prompt, prompt_2=None, device="cuda",
                                                      max_sequence_length=512)
        t1 = time.time()
        extra = {}
        if progresso:
            _escrever_progresso(progresso, 0, FLUX_PASSOS)

            def ao_fim_do_passo(pipe, passo, timestep, kwargs):
                _escrever_progresso(progresso, passo + 1, FLUX_PASSOS)
                return kwargs
            extra["callback_on_step_end"] = ao_fim_do_passo
        w, h = FMT[formato]
        img = self.pipe(prompt_embeds=emb.to("cuda"), pooled_prompt_embeds=pooled.to("cuda"), width=w, height=h,
                        num_inference_steps=FLUX_PASSOS, guidance_scale=0.0, max_sequence_length=512,
                        generator=torch.Generator("cpu").manual_seed(int(seed)), **extra).images[0]
        os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
        img.save(saida)
        torch.cuda.empty_cache()  # devolve o cache da placa entre imagens (clipe/voz podem precisar dela)
        _log(f"texto {t1 - t0:.0f} s, imagem {time.time() - t1:.0f} s: {saida}")
        return time.time() - t0

    def descarregar(self):
        import torch
        self.texto = self.pipe = None
        gc.collect()
        torch.cuda.empty_cache()


def atender(entrada=sys.stdin, saida=sys.stdout, flux=None):
    """Laço do processo residente: um pedido por linha, uma resposta por linha."""
    flux = flux or FluxResidente()
    for linha in entrada:
        if not linha.strip():
            continue
        try:
            p = json.loads(linha)
            prompt = str(p.get("prompt") or "").strip()
            if not prompt:
                raise ValueError("prompt vazio")
            # Já carregado: a memória ocupada é do próprio Flux; exigir placa livre faria esperar por si mesmo.
            ja_carregado = getattr(flux, "pipe", None) is not None
            exigencia = {"vram_mb": 0, "ram_gb": 0} if ja_carregado else {}
            with trava_gpu(f"flux residente {os.path.basename(p['saida'])}", **exigencia):
                segundos = flux.gerar(prompt, p["saida"], p.get("seed", 7001), p.get("formato", "v"),
                                      p.get("progresso"))
            resposta = {"ok": True, "saida": p["saida"], "segundos": round(segundos, 1)}
        except Exception as erro:  # um pedido ruim não derruba o processo
            _log(f"falhou: {erro!r}")
            resposta = {"ok": False, "erro": f"{type(erro).__name__}: {erro}"}
        saida.write(json.dumps(resposta, ensure_ascii=False) + "\n")
        saida.flush()
    flux.descarregar()
    _log("entrada fechada: modelos descarregados")


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    atender()
