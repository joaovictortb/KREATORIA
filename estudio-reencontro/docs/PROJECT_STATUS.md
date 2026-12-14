# Status do projeto

Atualizado em 14/12/2026.

## Narração (VoxCPM2 via Voice Studio) — ligada nesta fase
- `backend/app/motor_voz.py`: um WAV por bloco de texto, chamando `POST /generate` (engine `voxcpm2`).
- Blocos de texto em `PATCH /api/videos/{id}` (campo `blocos`). Narração sem blocos retorna 409.
- WAVs em `dados/audio/<serie>/p<parte>/narracao/<geracao>/bloco01.wav`; download por `GET /api/geracoes/{id}/arquivos/{indice}`.
- Erros: Voice Studio fora do ar, HTTP não-200, corpo que não é WAV, cancelamento entre blocos.
- Testes com `httpx.MockTransport` (sem GPU) e teste real pela API, com o perfil `demo0001` (Demo Voice):
  bloco de 2,5 s gerado, status `aguardando_aprovacao`, WAV baixado (200, audio/wav), aprovação ok.
- Problemas conhecidos: síntese lenta (~220 a 350 s por bloco de 2 s; causa não investigada, suspeita de
  modelo fora da GPU ou VRAM disputada). Voice Studio caiu duas vezes (access violation ao carregar o VoxCPM2;
  processo sumiu sem traceback numa segunda vez). Ele precisa ser reiniciado manualmente quando cai.

## Imagens (Flux) — código pronto, execução real PENDENTE
- `backend/app/motor_flux.py`: uma imagem 832x1216 (9:16) por cena via `estudio.flux_residente`, PNG em `dados/audio/...`.
- Cenas com prompt: `PUT /api/videos/{id}/cenas`. Imagens sem prompt retorna 409.
- Testado com processo residente falso (7 testes do motor, API com motor falso). **Não testado com Flux real.**
- Histórico: o SDXL falhou ao carregar (access violation / PanicException / MemoryError) e foi removido.
  Causa provável: pagefile de 13,9 GB totalmente usado + processos com ~25 GB de memória privada:
  Voice Studio (PID 20128, 14,3 GB) e `estudio.flux_residente` (PID 14224, 11 GB, não identificado).
- Tentado e descartado: `from_single_file` direto; `from_pretrained` (cache HF incompleto, só configs);
  leitura via numpy com patch do loader do diffusers (estoura memória / panic).
  Python 3.11 do Voice Studio mesmo erro. Não repetir sem liberar memória.

## Legendas (faster-whisper, CPU int8) — ligada nesta fase
- `backend/app/motor_legenda.py`: transcreve cada WAV da narração aprovada e grava `.srt` e `.json` por bloco.
- Entrada vem da última geração OK de narração do vídeo. Sem narração concluída, `gerar` retorna 409.
- Teste real via API: legenda de 2 s gerada em 1,3 s. Transcrição saiu "Deus, faz uma promessa abro."
  para o texto "Deus fez uma promessa a Abraão." (modelo base; qualidade aceitável, não perfeita).

## Pronto e verificado
- Modelo de domínio e derivação de status (`backend/app/dominio.py`).
- Regras de negócio: criar vídeo, gerar (409 se já ativa ou bloqueada), aprovar, pular, cancelar.
- Persistência JSON com escrita atômica, recarrega após reinício.
- SSE tipado com eventos `video.atualizado`, `geracao.criada`, `geracao.progresso`, `geracao.fim`, `erro.novo`.
- Leitura real de GPU (nvidia-smi) e do Voice Studio (porta 3900).
- Front com rotas: Ao vivo, Fila, Vídeos (lista e criação), Vídeo (trilho de etapas e ações), Erros.
- Testes: **31 passando** (`pytest`). Lint do backend: **ruff limpo**. Build do front: **ok**.
- Teste ponta a ponta com servidor real: criar, bloqueio, aprovar, gerar com erro explícito, SSE, SPA.

## Não feito (próximas fases)
- Motores reais pendentes: Flux (código pronto, falta execução real: depende de liberar o residente e a memória), montagem ffmpeg (depende de imagens), IP-Adapter. Gerar essas etapas termina em `erro` com "não conectado".
- Cenas: não há endpoint para criar/editar cenas. Sem cenas prontas, nenhuma etapa vira "aguarda você".
- Narradores, Biblioteca, Áudios, Agenda, Publicações, Redes, Monetização, Agentes, Integrações, Configurações.
- Migração de dados do painel antigo (esteira, estúdio, galeria).
- Reprovar e reprocessar via API e UI.
- Telemetria de preview ao vivo (frame do ffmpeg, progresso do Flux).
- Lint do front (não há ESLint configurado) e testes do front (Vitest). Hoje só build.
- Playwright e2e.
- Verificação visual no navegador: não feita nesta sessão. Só build e teste HTTP.

## Como rodar
Ver `README.md`.
