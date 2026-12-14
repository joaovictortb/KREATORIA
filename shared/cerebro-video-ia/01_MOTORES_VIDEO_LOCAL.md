# 01 — Motores de vídeo local (8 GB VRAM)

Máquina: RTX 5060 Ti 8 GB (Blackwell, precisa torch cu128 — já temos torch 2.11+cu128), 32 GB RAM.
Disco: modelos SEMPRE em `D:\models` (C: só tem 17 GB livres). Setar `HF_HOME=D:\caches\hf`.

## Hoje
- LTX-Video 0.9.8 2B distilled fp8 via diffusers (`estudio/animacao.py`). Funciona. Bom em água, camelos, vento. Fraco em rosto e mãos.
- Parallax (Ken Burns) no resto.

## Opções novas (ranking para nós)

| Modelo | Cabe em 8 GB? | Ponto forte | Custo de tempo | Status |
|---|---|---|---|---|
| **Wan 2.2 TI2V-5B** (GGUF/fp8) | Sim — doc oficial ComfyUI diz que cabe com offload | Melhor movimento/física que LTX 2B; 720p | ~10 min por clipe de 5 s (relato em placa 8 GB) | testar 1º |
| **LTX-2.3** 22B GGUF Q4_K_S (~10,7 GB arquivo) | Não confirmado (guias pedem 12 GB+) — com offload em RAM pode rodar lento | Gera **áudio junto** e aceita áudio→vídeo (boca sincronizada) | desconhecido | testar 2º |
| Wan 2.2 A14B (14B) | Não prático (12 GB+) | Melhor qualidade aberta | — | descartado |
| HunyuanVideo 1.5 | dúvida | bom realismo | lento | depois |

## Wan2GP (recomendação de ferramenta)
- github.com/deepbeepmeep/Wan2GP — interface web feita para pouca VRAM ("roda alguns modelos com 6 GB").
- Suporta: Wan 2.1/2.2, VACE, LTX-2 / LTX-2.3, Hunyuan, Flux, Qwen, Z-Image, InfiniteTalk/MultiTalk, TTS.
- v12.3 (jul/2026): upscaler "Chain of Zoom" e limitação de quadros p/ LTX2 com áudio.
- Vantagem: uma instalação cobre vídeo + lip-sync + edição de imagem. Pode ser chamado por linha de comando/fila → automatizável.
- Alternativa: ComfyUI (já existe `D:\Comfy-Desktop`) com nós GGUF. Mais flexível, mais manutenção.

## Regras práticas (fontes convergem)
- Resolução 480p ou 720p; dimensões múltiplas de 16 (vertical 480x832 / 720x1280).
- Usar GGUF Q8/Q5 + offload para RAM. Lançar com modo rápido.
- Depois: upscale 2x (Real-ESRGAN ou Chain of Zoom) + interpolação RIFE p/ 30 fps. Barato e melhora muito.
- Prompt de movimento curto e físico: "slow camera push-in, wind moves his robe, waves crash" — 1 ação por clipe.
- Clipe de 4–5 s. Mais que isso degrada.
- Usar a imagem SDXL já aprovada pelo @revisor como 1º quadro (image-to-video). Assim a revisão continua valendo.

## Orçamento de tempo por episódio
16 cenas × ~10 min = ~2h40 de GPU → rodar de madrugada pela fila (`trava_gpu`). Animar só cenas de ação (6–8) = ~1h20.

## Fontes
- [ThunderCompute](https://www.thundercompute.com/blog/best-open-source-ai-video-generation-models), [vdf.ai VRAM/licença](https://vdf.ai/blog/best-local-video-generation-models/), [Wan 2.2 8 GB ComfyUI](https://hamutetublog.com/en/wan22-image-to-video-8gb-vram-comfyui/), [Wan 2.2 testado 8 GB](https://www.alexanderharte.com/wan-2-2-comfyui-guide/), [RTX 5060 Ti + Wan2.2](https://discuss.huggingface.co/t/nvidia-geforce-rtx-5060-ti-and-wan2-2-model/170645)
- [LTX-2.3 GGUF unsloth](https://huggingface.co/unsloth/LTX-2.3-GGUF), [LTX-2.3 local relato](https://dev.to/local_ai_28441e061d716cb1/i-ran-ltx-23-locally-image-to-video-with-audio-no-cloud-required-30f1)
- [Wan2GP (fork com notas de versão)](https://github.com/rongxike/Wan2GP-DGX-SPARK), [Wan2GP README](https://huggingface.co/vidfom/wan2gp/blob/main/README.md)
