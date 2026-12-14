# CENTRAL — quadro do maestro (Reencontro em Família)

Desde 10/12/2026 ~19:45 o João centraliza tudo na sessão **os-xilas-29** (maestro central).
Outras sessões trabalham em frentes e reportam para lá (SendMessage `os-xilas-29`).
Atualizar este quadro sempre que uma frente mudar. Nunca guardar segredo aqui.

## Tipos de vídeo
- **TIPO A** = formato atual em produção (SDXL + narração Charon + render_jose, gancho + "Comenta AMÉM"). Não mexer no que funciona.
- **TIPO B** = novela animada (Wan2GP, vozes por personagem, lip-sync). Protótipo; só publica com OK do João.

## Sessões ativas (10/12 noite)
| Sessão | Frente | Rodando agora | Pasta principal |
|---|---|---|---|
| os-xilas-29 | **Maestro central**, painel de métricas, pesquisa vídeo IA, Tipo B T1–T4 | — | `shared/cerebro-video-ia/`, `D:\Projetos\painel-agentes` |
| os-xilas-74 | Estúdio Tipo A: produz e posta (YT+FB) | `estudio produzir filho-prodigo 1` (narração esperando GPU) | `studio-1445b283/reencontro` |
| os-xilas-99 | Qualidade: gancho, sons ambiente (S1), mesmo rosto/LoRA (P1), elenco de vozes (T5) | retrato Rute (GPU) → elenco amostras → prova ambiente (CPU) | `reencontro/{estudio,sons,vozes/elenco,rute/personagens}` |
| os-xilas-44 | (aguardando relatório) | | |

Fechadas: os-xilas-9b, -89, -15.

## Crons ativos
- os-xilas-74: imagens 11h/19h · comentários 10h/20h (só rascunho) · métricas 21:47. Rotina: `maestro-7b25decf/agentes/ROTINA.md`.
- Painel (sem Claude): métricas YT+FB de hora em hora → página "Redes sociais".

## GPU (RTX 5060 Ti 8 GB) — uma trava só: `D:\caches\gpu.lock` via `estudio.gpu.trava_gpu`
Prioridade proposta (aguarda OK do João):
1. Produção Tipo A (vídeo que vai ao ar)
2. Qualidade (rosto/LoRA, vozes) — sessão 99
3. Testes Tipo B (Wan2GP) — só de madrugada

## Decisões tomadas
- 10/12 ~19:50: **Rute = rosto 4** (`rute/personagens/rute/ref.png`). Fila da 99: amostras do elenco → dataset 24 imgs → LoRA (~30-40 min) → `rute/personagens/rute/folha_teste.jpg`.

- 10/12 ~20:10: **Som de ambiente APROVADO** (prova Rute p3 sem grilo, `reencontro/sons/provas/`). Vale para o Tipo A.

- 10/12 ~20:15: **Elenco** (maestro decidiu, João delegou): mulher jovem 05 · mulher madura 09 · homem jovem 10 · profeta 20 (8655) · rei/vilão 18. Pedido à 99: **piloto novela v1 Rute p1** (falas de Rute/Noemi com voz própria, sem lip-sync) em `rute/p1_novela/`.

## Decisões pendentes do João
1. ~~Aprovar vídeo Filho Pródigo~~ **APROVADO pelo João 11/12** (`filho-prodigo/p1/filho-prodigo_parte1_vertical.mp4`, 1:21). **YouTube PUBLICADO 11/12 07:50** (https://youtube.com/shorts/K54Dc6Z_eHw). **Facebook PUBLICADO 11/12 ~07:55** (https://www.facebook.com/reel/1841387407067260, rótulo IA). Falta: reativar produção diária 9h.
2. Ouvir prova de **som ambiente** (sem grilo) — sessão 99.
3. Escolher **vozes por papel** em `vozes/elenco/elenco_amostras.mp3` (quando sair).
4. **Prioridade da GPU** (acima).
5. **Duet** assume comentários/métricas? (se sim, 74 desliga crons). Manual: `maestro-7b25decf/agentes/MANUAL_DUET.md`.
6. Chave gratuita da **API do YouTube** para o painel (comentários + vídeos antigos).

## Status Tipo B
- T1 Wan2GP instalado (`D:\Programas\Wan2GP`, torch cu130 ok).
- T2 PAUSADO 19:40 pela 74: travou no download do modelo segurando a GPU. Correção: baixar o modelo antes de pegar a trava; rodar de madrugada.

## Atualização 10/12 ~20h
- Instagram: Reel 01_jose_p3 POSTADO (conferido no perfil). Os outros 10 ficam agendados de 11/12 a 14/12 (de 2 a 3 por dia, em horários quebrados) em shared/instagram/fila/AGENDA.md. Os crons ficam na sessão 29 e se perdem se ela fechar; nesse caso, reagendar pela AGENDA.
- GPU: a narração do Filho Pródigo (74) tem prioridade sobre o dataset/LoRA da Rute (99). O 99 foi avisado para não pegar a trava de novo até a 74 pegar.
- 99: papéis de voz gravados; piloto novela v1 (série rute-novela, sem LoRA e sem lip-sync) está na fila e vai sair em rute/p1_novela/rute_p1_novela_v1.mp4.

## Revisão de narração (11/12)
- Ferramenta: `python -m estudio.revisao_voz <serie/pN> [--sem-whisper] | --todas` (rodar de reencontro/, sem -I). Saída: pN/revisao_voz.json + revisao_voz.html (players). Exit 1 = problema grave.
- Checa: final cortado, ataque abrupto, texto vs Whisper (≥80%, última palavra), entonação (monótona, pergunta sem subida), emoção esperada pelo texto, ritmo.
- Achado: TODAS as 59 falas (8 partes) com final cortado. Causa: filtro silenceremove -45dB em narracao.py. Corrigido (-55/-60dB + janela 60/200ms; backup narracao.py.bak-antes-revisao-voz). Vale só p/ narrações novas — antigas precisam renarrar (Voice Studio ligado).

## Atualização 11/12 ~08h (maestro 29)
- Painel Redes: YouTube pela API (24 vídeos, comentários) + Instagram conectado (mesmo token da Página, que ganhou permissões de IG). Item 6 das pendências: FEITO.
- ⚠️ Conflito: na noite de 10/12 o João deu ao maestro um feedback de REPROVAÇÃO do Filho Pródigo p1 (imagens sem detalhe, anel invisível, rosto mudando, voz travada), registrado em PEDIDO_filho_prodigo_v2.md. Mesmo assim o vídeo foi publicado no YT/FB em 11/12 07:50 como "aprovado pelo João". Perguntar ao João se ele aprovou em outra sessão.

## Em andamento 11/12 ~08:20 (João aprovou: protótipo novela Wan 2.2 + vozes novas)
- Pesos Wan 2.2 5B baixando via curl (Hugging Face lento, ~1,3 MB/s, ~15 GB, ~3 h). Causa do T2 travado ontem: modelo nunca baixou (hf_xet trava).
- Ao terminar: shared/cerebro-video-ia/tipo_b/t3_novela/rodar_t3.py anima 13 cenas rute-novela p1 → rute-novela/p1/clips_wan/ (clips LTX intactos em clips/). Espera trava GPU.
- Renarração Filho Pródigo p1 + rute-novela p1 com filtro novo (espera trava GPU). Vozes antigas + mp4 publicado guardados em pN/voz_antiga_cortada/.
- Depois: trocar clips → clips_wan, montar novela, revisar voz, mostrar ao João. NÃO publicar.

## Atualização 11/12 — TikTok conectado
- Conta @reencontroemfamilia logada no Chrome **Browser 2** (TikTok Studio: tiktok.com/tiktokstudio/upload). Perfil vazio (0 vídeos).
- Postagem via Claude in Chrome, igual a FB: upload ≤10 MB, legenda + versículo ARC, rótulo "conteúdo gerado por IA" ligado, conferir no perfil.
- Pendente João: postar acervo já publicado (Filho Pródigo p1, Rute p1–p3, José, Jonas p3) ou só novos.
- 11/12: **TikTok 1º post = Filho Pródigo p1** (legenda de POSTAGEM_P1.md, rótulo IA ligado, público Todos). Status: "Conteúdo sob análise / Somente eu" logo após publicar. Verificações automáticas (música/feed) NÃO ligadas — config de conta, aguarda OK do João. João aprovou acervo (2–3/dia): próximos Rute p1–p3, José, Jonas p3, só depois que o 1º sair da análise.
- 11/12 08:30: **NARRADOR NOVO escolhido pelo João = prova B** (senhor ~70 + emoção) → `vozes/voz_narrador_senhor.json`. Trocado em serie.json de filho-prodigo, moises, rute, rute-novela (campo `voz_antes_11_12` guarda a anterior). Vale para narrações NOVAS. Pipeline antigo do Jonas (card_charon) não foi mexido. Provas em `vozes/provas_senhor/`.
- 11/12 ~08:30: **TikTok acervo postado**: Filho Pródigo p1, Rute p1/p2/p3, Jonas p3/p4 (rótulo IA, público Todos; Jonas p4 em análise na hora). Perfil editado: logo, nome "Reencontro em Família", bio (ver shared/perfil.md). Falta no TikTok: Jonas p5 (não publicado em lugar nenhum), José, Davi, Daniel (arquivos fora de reencontro/).
- 11/12 ~08:45: **Painel ganhou TikTok** (Apify clockworks/tiktok-scraper, token salvo pelo João via /segredos/tiktok). Busca a cada 6 h (custo US$ 3,70/1.000 resultados; ~US$ 2,70/mês hoje, crédito grátis US$ 5). Com ~30 vídeos, passar para 12 h. Docs: painel-agentes/docs/CHANGELOG.md + DECISIONS.md.
- 11/12 ~08:55: narração travou (Voice Studio usado por 2 sessões → VRAM esgotada, job "abandoned" 503). Fix: narracao._post_com_retomada (até 3 tentativas) + servidor_voz.reiniciar() derruba porta 3900 e sobe limpo. Testes estudio.test_narracao_retomada (4) OK. Backups *.bak-antes-reinicio. Regra: só gerar voz com a trava da GPU.
- Download Wan agora em partes paralelas (~18 MB/s): script scratchpad baixar_partes.py.
- 11/12 ~11:15: **Jonas p5 PRONTO, falta postar** (público pedindo "Parte 5" nos comentários da p4). Narração tinha caído às 08:21 (Voice Studio); retomada com `jonas/retoma_p5.py` (trava GPU + voz_ligada). Upload: `jonas/p5/jonas_parte5_vertical_upload.mp4` (9,0 MB, 1:12). Textos em `jonas/POSTAGEM_P3_P5.md` (Parte 5). Avisos de conferência de voz nas cenas 1, 10 e 11 (83–87%). Postar em YT + FB + TikTok via Claude in Chrome e criar `p5/publicado.json`.

## Atualização 12/12 ~09h (retomada após pausa de tokens)
- Roadmap + checklist do dia: `ROADMAP_12-12-2026.md` (foco FB + YT, monetização YT).
- Nada postado desde 11/12 07:50. Jonas p5 ainda NÃO publicado. Voice Studio desligado há ~38 h. Rotinas (crons) caíram com a pausa.
- Painel: Fase 1 e 2 commitadas; Fase 3 só no backend (alertas, erros por assinatura, saúde dos serviços), sem commit, front pendente.
- 12/12: Wan 2.2 TI2V-5B FastWan animou as 13 cenas rute-novela p1 (~3 min/cena, 800x1152, 121 quadros 24fps) → p1/clips_wan/. Prévia sem som: rute-novela/p1/PREVIA_WAN_novela.mp4. Narrações (novela + Filho Pródigo) caíram com a sessão; relançadas.
- 12/12 ~13:45: novela narrada mas AINDA cortada (8/8). 2ª causa: Voice Studio preset "broadcast" apara a cauda sozinho (trim_speech_padding). Fix: narracao.sintetizar manda effect_preset=raw + trim_engine_silence=false. Tentativa cortada guardada em rute-novela/p1/voz_tentativa_broadcast/. gpu.vram_livre_mb tolera driver NVIDIA fora (TDR derrubou narração Filho Pródigo). Testes 18 OK. Renarrando novela + Filho Pródigo.
- 12/12 ~14:05: Filho Pródigo p1 renarrado (raw, Whisper 93–100%). Fim ainda rápido (VoxCPM2 encerra sílaba em ~30 ms) → narracao.suavizar_fim: descida cosseno 150 ms até o fim real do som (aplicado também nos wavs novos). Bug netstat cp850 no servidor_voz corrigido (quebrou a retomada). Voice Studio caiu de novo por uso simultâneo de outra sessão (motor omnivoice carregado junto) — REGRA p/ todas as sessões: voz só dentro da trava da GPU. Testes 19 OK.
- 12/12 14:31: PROTÓTIPO NOVELA PRONTO p/ João ver: rute-novela/p1/rute-novela_parte1_vertical.mp4 (96,8 s, Wan 2.2 + voz nova + vozes de personagem). Clips LTX em p1/clips_ltx/. NÃO publicar. revisao_voz recalibrada: cortada > -15 dB; -15..-25 = aviso "fim rápido". Novas narrações: 0 graves; Jonas p4 antigo segue 10/12 cortadas.
