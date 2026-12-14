# 03 — Mesmo personagem em todas as cenas

Problema já visto: IP-Adapter deixava toda cena como retrato do mesmo homem. Hoje personagem é descrito em texto.

## Caminhos (do mais simples ao mais forte)
1. **Ficha fixa em texto** (atual): idade, barba, cor/tecido da roupa, acessório marcante (cajado, manto azul). Copiar idêntico em todo prompt. Grátis, funciona 70%.
2. **Folha de personagem (character sheet)**: gerar 1 imagem com frente/perfil/corpo inteiro, @revisor aprova = "rosto oficial".
3. **Edição por referência** — pega o rosto oficial e coloca em cena nova:
   - Flux Kontext dev GGUF: há fluxos ComfyUI para 6–8 GB (títulos de tutorial, não benchmark).
   - Qwen-Image-Edit-2511: pesado (fp8 ~20 GB); só versão quantizada, não confirmado em 8 GB.
4. **LoRA do personagem** (mais forte para série longa): treinar LoRA SDXL (Juggernaut) com 15–25 imagens da folha. OneTrainer/kohya rodam SDXL LoRA em 8 GB (lento, ~1–2 h). Só para personagens recorrentes (Jonas, José, Davi).
5. **No vídeo**: animar a partir da imagem aprovada (image-to-video) mantém o rosto; Wan 2.2 "primeiro e último quadro" + Kontext mantém entre clipes.

Recomendação: 1+2 já; testar 3 (Kontext GGUF via Wan2GP/ComfyUI); 4 só se série tiver 5+ partes.

## Fontes
- [Qwen Edit multi-ângulo](https://stable-diffusion-art.com/qwen-image-edit-multiple-angle-lora/), [Qwen Edit 2511 ComfyUI](https://docs.comfy.org/tutorials/image/qwen/qwen-image-edit-2511), [dataset LoRA com Qwen Edit](https://weirdwonderfulai.art/comfyui/qwen-image-edit-can-create-character-consistent-lora-dataset/), [Flux Kontext dev](https://diffusiondoodles.substack.com/p/flux1-kontext-dev-multimodal-image), [RunComfy guias LoRA](https://www.runcomfy.com/trainer/how-tos), [RTX 4060 LTX-2 vs Wan2](https://ruukablog.blogspot.com/2026/03/training-custom-lora-for-z-image-turbo.html)
