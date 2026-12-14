# Pedido: Filho Pródigo p1 — v2 (João NÃO aprovou a v1, 10/12 noite)
Dono: sessão de produção (studio / ex-os-xilas-74). Não publicar a v1.

1. Imagens mais detalhadas: cada objeto narrado precisa aparecer CLARAMENTE (anel no dedo, túnica, sandálias, novilho, abraço). Fazer plano-detalhe (close) do objeto; passe de detailer/inpaint em mãos e rostos; upscale 2x + img2img leve. Na conferência, confirmar que o objeto narrado está visível em cada cena; se não estiver, gerar de novo.
2. Consistência: pai e filho com o mesmo rosto, cabelo, barba e roupa em todas as cenas. Ficha de personagem + IP-Adapter FaceID/InstantID (SDXL Juggernaut) com retrato aprovado, ou LoRA rápido (mesmo pipeline do LoRA da Rute). Prompt e seed de personagem fixos.
3. Narração: mais humana e emocionada; hoje soa travada. Voz de senhor idoso, bonita e melancólica. Pesquisar TTS local: VoxCPM2 voice design + instrução de emoção (base voz_F_senhor), Chatterbox Multilingual (exaggeration, pt), IndexTTS-2 (suporte a PT não confirmado). Usar pausas e pontuação. Gerar 3 amostras de ~15 s com o mesmo trecho (a volta do filho e o abraço); o João escolhe ANTES do render final.
GPU: piloto novela (curto) primeiro; depois a v2 tem prioridade.

## Adendo do João (11/12 manhã), vale para TODOS os vídeos novos
- Edição mais caprichada: narração mais emocional; NÃO cortar o final das falas (deixar uma folga de ~300 ms + fade); transição profissional entre as vozes (crossfade curto, música baixando sob a fala/ducking).
- Imagens e movimento melhores: reavaliar os modelos de vídeo (Wan 2.2, LTX-2, HunyuanVideo 1.5 e o que houver de mais novo) contra o pipeline atual; ver shared/cerebro-video-ia/01_MOTORES_VIDEO_LOCAL.md.
- Painel: adicionar Instagram (e depois TikTok) às métricas.
