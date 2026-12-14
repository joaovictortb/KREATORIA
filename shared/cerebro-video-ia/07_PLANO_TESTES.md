# 07 — Plano de testes do TIPO B (novela) (um por vez, registrar em FICHA_EXPERIMENTO.md)

GPU compartilhada: todo teste usa `trava_gpu` e roda fora do horário da produção. Modelos em `D:\models`.

| # | Teste | Critério de sucesso | Status |
|---|---|---|---|
| T1 | Instalar Wan2GP em `D:\Programas\Wan2GP` (venv próprio, torch cu128) | abre a interface, gera 1 clipe | aprovado 10/12 — em andamento |
| T2 | Wan 2.2 TI2V-5B: 3 cenas de Jonas já aprovadas, 5 s, 720x1280 | melhor que LTX 0.9.8 no olho do @revisor; ≤ 15 min/clipe | pendente |
| T3 | LTX-2.3 Q4 I2V com áudio | roda em 8 GB sem travar; qualidade | pendente |
| T4 | InfiniteTalk 480p: Jonas falando "Lançai-me ao mar" (Jonas 1:12 ARC), voz VoxCPM | boca sincronizada aceitável, ≤ 40 min | pendente |
| T5 | Elenco de vozes: 20 locutores MLS PT (sessão os-xilas-99, `estudio/elenco.py`), amostras p/ João escolher papéis | João aprova vozes | em andamento (sessão os-xilas-99) |
| T6 | Piloto novela: Jonas ep.1, 80 s, 2 falas lip-sync, efeitos de mar | João aprova; publicar e medir 48 h vs Jonas atual | pendente |
| T7 | Upscale 2x + RIFE 30 fps nos clipes | ganho visível, sem artefato | pendente |
| T8 | (pago, opcional) gancho via Veo 3.1 Lite | só se T2/T3 falharem e João autorizar | bloqueado |
| S1 | Sons de ambiente por cena (sessão os-xilas-99): `estudio/sons.py`, biblioteca `reencontro/sons/` (5 sintetizados + 6 do Commons PD/CC0/CC BY), `"ambiente": true` no serie.json; ambiente abaixa quando o narrador fala | João aprova a prova; vale p/ TIPO A e B | **aprovado pelo João 10/12** ("tá ótimo", sem grilo) — padrão Tipo A, ligar com `"ambiente": true` |
| P1 | Mesmo rosto: LoRA SDXL por personagem (sessão os-xilas-99), dataset gerado de 1 retrato aprovado | rosto igual em 10 cenas variadas, sem "retrato repetido" | em andamento |

## Log
- 10/12/2026: pesquisa feita, cérebro criado. Nada instalado ainda.
- 10/12/2026 noite: João aprovou. Formato atual = TIPO A (segue igual); novela = TIPO B (protótipo). Iniciando T1.

- 10/12/2026 noite: João aprovou prioridades (sons → mesmo rosto → vozes → Wan → lip-sync). Sessão os-xilas-99 pegou S1 e P1; T1–T8 seguem com o agente de vídeo. GPU: sempre via `trava_gpu`.
- 10/12/2026 ~19:30: S1 pronto (prova Rute p3 com ambiente). P1: módulo `estudio/personagem.py` pronto, Rute na fila da placa. T5 assumido pela sessão os-xilas-99 (`estudio/elenco.py`, 20 refs extraídas). Jesus/Deus: voz do narrador (decisão João).

- 12/12/2026 ~12:00: João aprovou as cenas 01 a 05 do T3 (novela Rute, Wan 2.2) para seguir os testes. Nada publicado. Pendente: decisão sobre pausar T3 para o teste de clipe do estúdio (LTX).

- 12/12/2026 ~12:35: João aprovou todas as cenas da novela (T3, cenas 01 a 13) como teste. Nada publicado. Pendente: resultado do teste de clipe do estúdio (LTX).
