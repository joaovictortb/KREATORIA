# 02 — Novela: voz por personagem, boca sincronizada, som

## Ideia
Episódio = narrador (voz atual, clone Charon) + **2–3 falas curtas de personagens** com voz própria e boca mexendo.
Não precisa o vídeo inteiro falado: lip-sync é caro em 8 GB. Falas em close-up são o que dá cara de "novela".

## 1. Vozes (local, já temos base)
- Motor: VoxCPM2 (já em uso, aceita instrução de estilo, PT suportado). Toda fala conferida pelo Whisper.
- **Uma referência de voz fixa por personagem** (igual persona visual). Guardar em `vozes/personagens/<serie>/<nome>.wav` + ficha (idade, timbre, emoção base).
- Fonte de referências livres: Multilingual LibriSpeech PT (CC BY 4.0) — escolher locutores por idade/sexo. Já usamos locutor 8655.
- Elenco padrão sugerido:
  | Papel | Timbre |
  |---|---|
  | Narrador | senhor calmo (atual, não mexer) |
  | Herói jovem (Davi, José, Daniel) | homem 20–30, claro |
  | Profeta/patriarca (Jonas, Moisés, Abraão) | homem 50+, grave |
  | Mulher (Rute, Noemi, Ester) | 2 vozes: jovem e madura |
  | Rei/vilão (Faraó, Nabucodonosor) | grave, lento, + leve reverb |
  | **Deus** | nunca rosto; voz grave + reverb longo + eco; só texto bíblico literal |
  | **Jesus** | rosto nunca (regra); fala em off ou de costas; só texto ARC literal |
- Emoção: instrução de estilo do VoxCPM ("com medo, sussurrando", "gritando de alegria") + pontuação. Testar IndexTTS-2 (controle fino de emoção) — suporte a PT **não confirmado**.

## 2. Boca sincronizada (lip-sync)
| Opção | Base | VRAM | Notas |
|---|---|---|---|
| **InfiniteTalk** (MeiGen, Apache 2.0) | Wan 2.1 14B | modo baixa VRAM (`--num_persistent_param_in_dit 0`); relatos 6 GB a 480p a 12 GB+ | mexe lábio, cabeça e corpo; existe no Wan2GP; lento (~30 min por clipe relatado em 8 GB) |
| **MultiTalk** | Wan 2.1 | idem | **2 personagens conversando** na mesma cena |
| LTX-2.3 áudio→vídeo | LTX-2.3 22B | 12 GB+ recomendados | promete boa sincronia; não testado em 8 GB |
| LatentSync 1.6 | SD | ~18 GB | fora |
| SadTalker | leve | pouca | só rosto, aparência antiga — último recurso |

Uso: imagem aprovada (close de rosto, boca visível, barba não cobrindo lábio) + áudio da fala → clipe 3–6 s 480p → upscale.

## 3. Som (barato e faz muita diferença)
- Camadas: narração (−14 LUFS final) > falas > música (−30 LUFS, já usamos) > efeitos ambiente (−24 a −28).
- Efeitos: biblioteca CC0 local (Freesound CC0, Sonniss GDC pack gratuito) organizada por tag: mar, tempestade, vento deserto, multidão, fogo, ovelhas, porta de pedra, espada.
- Opção geradora local: MMAudio (vídeo→áudio, foley sincronizado) — VRAM em 8 GB **não verificada**. LTX-2.3 já gera áudio ambiente junto.
- Silêncio antes de frase forte (0,8 s) = tensão.

## Fontes
- [InfiniteTalk GitHub](https://github.com/MeiGen-AI/InfiniteTalk), [relato 6 GB 480p](https://dev.to/local_ai_28441e061d716cb1/infinitetalk-i-gave-a-portrait-a-voice-it-took-one-audio-file-and-zero-cloud-services-2g8), [API wrapper 12 GB+](https://github.com/mister36/talking-video), [comparativo lip-sync 2026](https://instavar.com/research/ai-video/open-source-lip-sync-models), [lista sadtalker.ai](https://sadtalker.ai/open-source-lip-sync-models), [InfiniteTalk 2 falantes baixa VRAM (vídeo)](https://www.youtube.com/watch?v=oe6fD5cmXBs), [Wan S2V+InfiniteTalk 8 GB](https://infinitetalk.org/lip-sync-video-to-video)
- [Guia TTS open source 2026](https://tts.ai/blog/open-source-text-to-speech-guide-2026/?lang=pt), [Top TTS 2026](https://www.scriptbyai.com/best-open-source-tts-models/), [STIL 2026 TTS PT](https://aclanthology.org/2026.stil-1.29.pdf)
