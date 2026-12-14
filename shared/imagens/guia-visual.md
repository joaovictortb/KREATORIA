# Guia visual — Reencontro em Família | Fé e Lar

Atualizado 2026-12-03 (Designer). Voz dos Reels: masculina grave (ver seção Narração). Vale para Instagram @reencontroemfamilia e Página Facebook.

## Paleta
- Creme (fundo): #F7EEE1 — vinheta suave até #ECDDC6 nas bordas
- Marrom espresso (texto principal): #33241D — contraste 12.9:1 no creme
- Terracota (destaque, 2ª linha): #B4553A — contraste 4.25:1 (só em texto grande)
- Ouro suave (filetes, raios, moldura interna): #C9A063 — contraste 2.1:1 (só decorativo)
- Ouro escuro (texto pequeno / referência bíblica): #8A6630 — contraste ~5:1
- Evitar: dourado claro como cor de texto pequeno (ilegível no celular).

## Tipografia
- Títulos e versículo: Playfair Display (Bold / SemiBold / Medium Italic)
- Legendas, referências e microtexto: Nunito SemiBold com entreletra leve
- Arquivos das fontes: shared/imagens/fontes (variáveis, do Google Fonts)
- Mínimo de 48 px em peça 1080; referência bíblica nunca abaixo de 16 px em capa 820.

## Marca (símbolo)
- Emblema: anel terracota + anel fino dourado interno + cruz espresso ao centro; raios dourados só na capa.
- Motivo "celestial" herdado do Emblema Celestial aprovado (raios + luz), sem pombas/rostos.
- Nome sempre em duas linhas: "Reencontro" (Bold espresso) / "em Família" (itálico terracota).

## Formatos e segurança
- Feed 1080x1350 (4:5), Reels/Stories 1080x1920 (9:16), perfil 1080x1080.
- Avatar: conteúdo dentro do círculo de raio 495 px (90% de 540) — nada além disso.
- Capa Facebook: 820x312 (desktop) e 640x360 (mobile), mesma composição centralizada; conteúdo dentro de 64% da largura para sobreviver ao recorte do celular e ao avatar sobreposto à esquerda.
- Margem mínima 10% nas bordas de qualquer peça.

## Regras invioláveis
- Nenhum rosto gerado por IA (de Jesus ou de pessoas).
- Versículo sempre com livro, capítulo, versículo e tradução; texto copiado, sem adaptar.
- Sem promessa de milagre, cura, ganho financeiro ou salvação garantida.

## Registro de reprovações
- 2026-12-03: 1ª logo (círculo azul-marinho/dourado/creme com família ao redor de uma Bíblia) reprovada pelo João — motivo não registrado. Evitar aglomerado de pessoas dentro do emblema.

## Entrega (regra do João, 2026-12-03)
- Toda peça gerada (imagem, capa, vídeo) vai para o canal #instagram-religioso, com os arquivos anexados na mensagem — nunca só o caminho no computador.
- Cada entrega leva uma linha dizendo qual versículo/fonte foi usado e o que foi trocado do pedido original.
- Peças antigas já entregues: repostar no canal com os arquivos anexados.

## Fonte de imagem — local SDXL (padrão novo, 03/12/2026)
O João decidiu ir de geração LOCAL de imagem (sem custo, sem chave paga). É a fonte padrão das cenas NOVAS; a gravura do Wikimedia continua como fallback.
- Gerador: shared\imagens\scripts\gerar_imagem_sdxl.py — SDXL base 1.0 em D:\models\sd_xl_base_1.0.safetensors (RTX 5060 Ti, 8 GB VRAM), ~25 s/imagem.
- Comando: `python -u gerar_imagem_sdxl.py --offload --steps 30 --cfg 5.5 --w 832 --h 1216 --seed 7 --out saida.png --prompt "..."`
  - `--offload` é OBRIGATÓRIO (sem ele a geração trava por thrash de VRAM).
  - Feed: gere em 1024x1024 (`--w 1024 --h 1024`) ou 832x1216 e recorte para 1080x1350.
- Lote: `gerar_cenas_seq.py` lê `cenas_reels_sdxl.json` (id + prompt) e gera 1 imagem por processo, com pausa e retry. Para cena de outra passagem, só editar esse json.
- Rode UMA instância só: dois geradores simultâneos brigam pela VRAM e crasham (rc 3225477...).
- O negative prompt já bloqueia texto/logo/rosto deformado; os prompts usam "no people", "back to camera", "faces not visible" ou mãos — continua valendo a regra inviolável de NENHUM rosto gerado por IA.
- Grave tudo em D: (D:\tmp ou D:\shared) — o C: está apertado.

## Reels 9:16 (1080x1920) — receita fixa v3 (padrão aprovado 03/12/2026)
Narração contínua, barra fixa e cartão final. É o padrão que o João aprovou; o v2 (pausas de até 2,4 s e 57% de silêncio) está morto.
- Arte: cenas geradas LOCAL com SDXL (ver "Fonte de imagem") — fotografia cinematográfica, sem rosto (costas, mãos, paisagem), paleta quente e grão de filme. Fallback: gravura/pintura clássica de domínio público (Wikimedia Commons) com moldura fina e tratamento sépia/quente. Nunca rosto gerado por IA.
- Barra fixa no vídeo inteiro: referência + versão (ARC) à esquerda, @reencontroemfamilia à direita.
- Cada cena tem kicker de contexto (ouro, 40 px), headline curta (Playfair creme) e UMA linha de apoio — máx. 3 níveis de texto por cena. No v3.1 (revisão do @perfil): o crédito da obra SAI da cena e vai para o cartão final (autor · obra · domínio público · Wikimedia Commons), legível (28-32 px) e sem cinza sobre cinza.
- Legenda contínua da narração embaixo: 2 linhas, fundo translúcido. Nenhuma cue parada > ~3,5 s — quebra no fim da frase e, se preciso, nas vírgulas (legibilidade 40+).
- Cartão final padrão em todo Reel: emblema + @perfil + “A Palavra todos os dias” + referência. Duração 3 a 5 s; **padrão atual 5,2 s** (decisão do Maestro, 03/12/2026: público 40+ precisa de tempo para ler a frase e o @). **Emblema: exibir ~620 px centralizado via `.scene .outroBox .emblema` (especificidade 0,2,1), NUNCA deixar a regra global `.scene img` (0,1,1, object-fit:cover) pegar o PNG do emblema** — era isso que esticava o lockup em tela cheia, cortava as letras e pintava o fundo de creme (o "emblema cortado" 2x). Verificar no quadro do cartão: luminância média <90 e caixa clara ~620 px (não 1080).
- Música ambiente de fundo (obrigatória — o v3 saiu com voz seca e o João cobrou): pad sintetizado SEM licença (nada de música de terceiros), misturado DEPOIS do render com `scripts/mix_pad_ambiente.py entrada.mp4 saida.mp4 0.75` (copia o vídeo com `-c:v copy`, só refaz o áudio). Régua: pad ≤ -30 dBFS RMS, ~15 dB abaixo da narração (narração ~-15 dBFS / -14 LUFS integrado) — “bem baixinha” mas audível nos vãos.
- Área segura da UI do Instagram: topo ≥250 px, base ≤1320 px, laterais ≥120 px. No template: topbar top 252, credit 342, cap bottom 820 (y≈1100), sub bottom 600 (y=1320), laterais 120.
- Ritmo (regra dura): sem pausa morta e pausa entre blocos ≤0,35 s. Métrica oficial, a mesma para todo mundo (03/12/2026): `ffmpeg -i reel.mp4 -af silencedetect=noise=-40dB:d=0.25 -f null -` → **fala ≥75% e maior pausa ≤0,8 s**. A régua de “≥90% de fala” sai de outro threshold e não se reproduz: não usar. Ver “Narração”.
- Export: H.264 1080x1920 + AAC, 30 fps, ≤50 MB (limite de anexo). Reencode do master: `ffmpeg -c:v libx264 -preset medium -crf 22 -maxrate 9M -bufsize 18M -pix_fmt yuv420p -movflags +faststart -c:a copy` (vira ~20-23 MB).
- Pipeline (v3.2, atual): shared\imagens\scripts\build_reel_v31.py + reel_v31_template.html, com spec_reel-<slug>-v31.json (um por Reel). O v3 usa build_reel_v3_retime.py + reel_v3_template.html, com spec_reel-<slug>.json. Reaproveita os mp3 por bloco de shared\imagens\_voz_gemini (não gasta cota de TTS), corta o silêncio das pontas, compacta as pausas internas do bloco (STOP_DUR 0,30 / STOP_SIL 0,20 / -40 dB), concatena com GAP 0,25 s e gera o index.html. Bloco com `"hide_topbar": true` oculta a barra fixa naquela cena (usado no trecho do versículo para não duplicar a referência com o kicker). Depois `npm run render` (hyperframes 0.10.10) na pasta do projeto. **Armadilha:** o `npm run render` não sobrescreve `renders\final.mp4` — o arquivo novo é o que sai com data no nome. Conferir mtime em `renders\` e usar esse (o `final.mp4` fica velho).
- Cota: Gemini TTS 10 requisições/dia por modelo — cache por bloco é obrigatório. Disco: o render falha com menos de ~1 GB livre.
- Entrega sempre com capa 1080x1920 separada (quadro 1 sem animação) e contact sheet dos frames.

## Narração – padrão obrigatório (regra do João Victor, 03/12/2026 — ATUALIZADA)
- Voz masculina GRAVE, tipo narração de Bíblia (mais velha). Nada de voz feminina nos Reels.
- Motor: Gemini TTS `gemini-2.5-flash-preview-tts`, voz `Charon` (grave e natural, ~94-107 Hz). Sem pitch artificial.
- Aposentado o edge-tts com pitch forçado (`pt-BR-AntonioNeural`, -18Hz, +25%): era a causa do som robótico (retorno do João: "horrível, quero qualidade"). Não usar mais em Reel novo.
- Texto narrado: vem de `narr_fix` de cada bloco em reel_data.py, copiado sem adaptar.
- Ritmo (padrão v3, 03/12/2026 — substitui os 0,75 s de respiro do v2): narração contínua, pausa entre blocos ≤0,35 s (GAP 0,25 s) e pausas internas do bloco compactadas (STOP_DUR 0,30 / STOP_SIL 0,20 / -40 dB). `atempo=1.15` continua valendo.
- Régua de medição (única, 03/12/2026): `ffmpeg -i reel.mp4 -af silencedetect=noise=-40dB:d=0.25 -f null -`; alvo real na prática: **fala ≥75% e maior pausa ≤0,8 s**. Referência medida no dia: Efésios 79,5% / pausa 0,74 s, Rute 77,8% / 0,68 s (no v2-motion: 83,7% e 79,2%, mas com pausas de 1,31 s e 1,61 s — o que o João via como “narração só no começo” eram as pausas mortas de ~1,5 s, não o total de silêncio).
- Módulo de voz: shared\imagens\scripts\tts_gemini.py (`synth(texto, mp3, voice='Charon')`; lê `GOOGLE_IMAGE_KEY` do ambiente; equalização leve + loudnorm + mp3 192k).
- Renderer atual (v3.1): shared\imagens\scripts\build_reel_v31.py + reel_v31_template.html (HyperFrames) — base para Reel novo, com as correções da revisão do @perfil (máx. 3 níveis de texto por cena, crédito no cartão final, emblema com margem, gravuras normalizadas em ~110-125 de luminância, versículo longo dividido em 2 beats). O `build_reel_v3_retime.py` fica como v3 (superado); o `gerar_reels_voz_natural.py` é v2 (pausas longas), não usar.
- `gerar_reels.py` (edge-tts) está aposentado: se for rodado, para com aviso.
- Conferência sem ouvir (F0 mediano do áudio): voz aprovada ~94-107 Hz. Se medir acima de ~140 Hz, a voz está errada.
- Sempre ouvir antes de entregar: grave e natural, rápido mas não arrastado.
- Semana 1: os dois Reels estão na versão v3.1 (`..._reel-v31-1080x1920.mp4`) — Rute 1:16 (35,6 s / 21,7 MB) e Efésios 4:32 (34,7 s / 36,5 MB), com voz de senhor (grave), pad de fundo e as correções do @perfil. São a referência de qualidade e vão para publicação.


## Narração — voz de senhor (variante v3g)

Regra do João (2026-12-03): a narração deve soar como um senhor de idade, avô lendo a Bíblia — grave, quente, humana.

- Voz base: Gemini TTS `gemini-2.5-flash-preview-tts`, voz `Charon`, cache em `_voz_gemini/*_t115.mp3`.
- Aprofundamento grátis (sem cota de TTS), lote: `scripts/voz_grave_lote.py` (no workspace do Maestro) lê os `*_t115.mp3` e grava `_voz_gemini/grave/<bloco>_grave.mp3`.
  Filtro: `rubberband=pitch=0.914:formant=shifted:transients=crisp,highpass=f=65,equalizer=f=95:t=q:w=1.0:g=3.0,equalizer=f=220:t=q:w=1.2:g=1.0,equalizer=f=3200:t=q:w=1.5:g=-1.5,acompressor=threshold=-22dB:ratio=3:attack=10:release=200,loudnorm=I=-16:TP=-1.5:LRA=9`
  Medido: F0 99 -> 91 Hz, duração preservada (95% da "idade" vem daqui, não do atempo).
- Specs prontos: `scripts/spec_reel-rute-v3g.json`, `scripts/spec_reel-efesios-v3g.json` (chunks apontando para `grave/`). Build: `python scripts/build_reel_v3_retime.py reel-rute-v3g`.
- Projeto de vídeo novo nasce sem `package.json`: copie o de um projeto v3 existente antes de `npm run render`.
- Cota grátis do TTS: ~10 requisições/dia; estourou = HTTP 429. `gemini-2.5-pro-preview-tts` tem limite 0 no free tier (não serve).

## Cartao final dos Reels (definido em 03/12/2026, apos correcao pedida pelo Joao)
- Emblema: 620x620, centralizado (x=540), margem de 52px antes do texto, PNG com fundo TRANSPARENTE (v3.3, 3ª revisão): `emblema-margem-transp.png` (flood-fill do fundo branco, crop no bbox do conteúdo), sem border-radius nem anel dourado; `filter: drop-shadow(0 18px 34px rgba(0,0,0,.55))` no lugar (segue a silhueta, não a caixa). O fundo branco opaco era o "adesivo colado" que o @perfil barrou.
- Nunca deixar a regra generica `.scene img` esticar o emblema em tela cheia: usar seletor especifico `.scene .outroBox .emblema` com position:static.
- Ordem abaixo da logo: @ do perfil (76px) > fio dourado > frase da marca > referencia (ARC) > creditos das obras (30px).
- Conferir o último quadro medindo: luminância média <90 (fundo escuro), logo ~620 de largura, near-white ~2% (= estrelas; ~18% seria o quadrado branco de volta), cantos escuros, texto sem sobreposição. Template corrigido exige novo render.
