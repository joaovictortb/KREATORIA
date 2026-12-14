# Pesquisa de qualidade: 10/12/2026

Regra do João: tudo local e gratuito (placa de vídeo, processador e a máquina dele). Foco em YouTube e Facebook.

## 1. O que os nossos números dizem (YouTube Studio, últimos 28 dias)

| Vídeo | Visualizações |
|---|---|
| José do Egito parte 2 | 496 |
| O Filho Pródigo | 445 |
| José do Egito parte 3 | 424 |
| José do Egito parte 1 | 399 |
| Daniel parte 1 | 324 |
| Davi e Golias partes 1 e 2 | 235 e 248 |
| Jonas parte 1 | 204 (publicado em 09/12) |
| Rute 1:16 | 194 |
| Salmo 91 | 11 |
| Perdão na família (reflexão) | 2 |

- **História com enredo funciona, reflexão solta não.** A diferença é de 2 a 11 visualizações contra 200 a 500. Prioridade total para histórias bíblicas em série.
- **Só 25,3% continuam assistindo** quando o Short aparece no feed; 74,7% passam direto. E 94% das visualizações vêm do feed de Shorts. **O primeiro segundo é o ponto mais importante a melhorar.**
- **A série prende quem fica.** Há comentário de espectador pedindo "Continue" no José parte 1. Mas Daniel parte 2 teve 6 visualizações contra 324 da parte 1, então cada parte precisa funcionar sozinha, com gancho próprio.
- **Duração:** os melhores ficaram entre 50 e 65 s. Manter de 45 a 60 s por parte.
- Total: 2,9 mil visualizações, 236 curtidas e 23 inscritos novos em 28 dias.

## 2. Imagens com mais detalhe (local)

**Fórmula do prompt** (inglês, até 77 tokens, nesta ordem):

1. Estilo: `epic biblical oil painting, cinematic composition`
2. Quem e a ação exata da frase: `old Moses stretching his staff over the sea`
3. Enquadramento: `seen from behind`, `low angle`, `close-up of hands`, `aerial view`
4. Cenário e detalhes da época: `rocky shore`, `bronze armor`, `linen tunics`, `clay oil lamps`
5. Luz e hora do dia: `moonlit storm clouds`, `golden dawn light`
6. Atmosfera: `mist`, `dust in the air`, `spray`

Evitar adjetivos vazios ("beautiful", "amazing"). Cada palavra precisa descrever algo visível.

**O que muda no fluxo:**

- **Sem rosto de referência por padrão.** O personagem é descrito no texto. O IP-Adapter deixava todas as cenas como retrato do mesmo homem.
- **Duas ou três versões por cena, e a melhor é escolhida na folha de revisão.** O tempo não importa.
- **Refino em alta resolução, sem download:** gerar em 832x1216, ampliar 1,5x e passar de novo pelo SDXL com força baixa (0,3). Isso acrescenta detalhe em rosto, tecido e água.
- **Modelo melhor (precisa de download, cerca de 7 GB, gratuito):** a pesquisa aponta o Juggernaut XL como o melhor SDXL geral para luz cinematográfica e clima. Roda em 8 GB. O Flux em GGUF é melhor no papel, mas as fontes divergem sobre rodar bem em 8 GB.
- **Animação (LTX) nas cenas de ação:** gente andando, água, vento, fogo. Foi o que funcionou nos camelos do José.

## 3. Narração mais real (local)

- O VoxCPM2, que já usamos, é o candidato mais forte entre os modelos locais. Ele aceita instrução de estilo e o português está entre as línguas suportadas.
  - O F5-TTS soa natural em português, mas erra mais palavras (cerca de 14% de erro num estudo).
  - Um estudo de 2026 mostra que a entonação emotiva ainda é o ponto fraco dos modelos em português. Por isso testamos sempre ouvindo.
- **Senhor idoso e pausado:**
  - velocidade 0,85 a 0,9;
  - 0,6 s de respiro entre frases (já está no fluxo);
  - instrução de estilo do tipo "avô contando história, calmo, grave";
  - pontuação que pede pausa ("E Moisés... estendeu a mão sobre o mar.").
- **Melhor caminho para realismo:** clonar a voz de um locutor idoso de verdade, com licença livre. O Multilingual LibriSpeech em português (CC BY 4.0) tem vários locutores; escolher um homem de voz madura. Hoje usamos o locutor 8655.
- Toda fala continua conferida pelo Whisper.

## 4. Roteiro e formato

- **Gancho no primeiro segundo**, sem tela de título:
  - a imagem mais forte da história, já em movimento;
  - uma frase de conflito ("Ele foi jogado ao mar... e um peixe o engoliu vivo.");
  - só depois o começo da história.
- Partes de 45 a 60 s. Cada uma abre com gancho e fecha com suspense e "continua na parte N".
- Comentário fixado com o link da parte anterior e o aviso da próxima. Postar as partes em dias seguidos, no mesmo horário.
- Texto bíblico fiel à ARC, com a referência no topo.
- **Próximas histórias, as mais visuais e dramáticas:**
  1. Moisés e o Mar Vermelho
  2. Noé e a arca
  3. Sansão
  4. Elias e os profetas de Baal
  5. Jesus acalma a tempestade
  6. Pedro anda sobre as águas
  7. A ressurreição de Lázaro
  8. Abraão e Isaque
  9. Gideão
  10. Ester

## Fontes

- Modelos de imagem: [InsiderLLM: checkpoints locais 2026](https://insiderllm.com/guides/best-photorealism-checkpoints-local-image-generation/), [PromptZone: melhores SDXL 2026](https://www.promptzone.com/tara_suzuki/best-sdxl-models-in-2026-realistic-anime-and-all-purpose-checkpoints-116), [Flux vs SDXL vs SD 3.5](https://dev.to/jovan_chan_9500711396d4e6/flux-vs-sdxl-vs-sd-35-which-to-run-in-2026-d86), [InsiderLLM: estilos e fluxos](https://insiderllm.com/guides/ai-art-styles-workflows-guide/)
- Voz: [Better Stack: VoxCPM2 local](https://betterstack.com/community/guides/ai/voxcpm2-local-tts/), [VoxCPM no PyPI](https://pypi.org/p/voxcpm), [STIL 2026: TTS em português](https://aclanthology.org/2026.stil-1.29.pdf), [EMNLP 2025: F5-TTS em português](https://aclanthology.org/anthology-files/pdf/emnlp/2025.emnlp-main.1780.pdf), [Soniqo: benchmarks de clonagem](https://soniqo.audio/pt/blog/voice-cloning-benchmarks)
- Formato: [Piktochart: duração de Shorts 2026](https://piktochart.com/pt-br/blog/qual-devera-ser-a-duracao-das-curtas-metragens-do-youtube/), [Metricool: tendências YouTube](https://metricool.com/pt/tendencias-youtube/), [Diário do Pará: vídeos bíblicos com IA](https://diariodopara.com.br/noticias/brasil/videos-de-ia-sobre-a-biblia-viralizam-e-viram-tema-de-mentoria/), [SocialPilot: algoritmo do Facebook](https://www.socialpilot.co/blog/facebook-algorithm), [404 Media: conteúdo cristão com IA](https://www.404media.co/why-do-christians-love-ai-slop/)
