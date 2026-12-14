# Status do projeto

Atualizado em 14/12/2026.

## Fase 4 do plano de melhorias (0.9.0) — modelos de estilo
- Estilos prontos e próprios, com amostra real, aplicação em lote e herança dentro da série.
- **Verificado na tela:** criar, editar, aplicar em dois vídeos, aplicar de novo, apagar; celular; uma montagem real
  com cor e letra trocadas.
- **Não verificado:** os estilos de pintura no Flux real, e o volume da música de ouvido.

## Fase 3 do plano de melhorias (0.8.0) — tempo real e telas novas
- "Aprovar": o material de todos os vídeos em sequência, com teclas A (aprova), J e K (anda na lista).
- Barra lateral com contadores e o que está rodando, em qualquer página. Avisos quando algo fica pronto ou falha.
- Vídeos em quadro ou lista. Etapas agrupadas por ramo. Imagem ampliada com setas e troca de tomada.
- Erros mostra só o que está pendente, com "Repetir". Tempo por item é a mediana medida, nunca previsão.
- **Verificado na tela:** tudo acima no computador e no celular; avanço sem nova leitura da API; queda e volta do
  servidor com um rascunho aberto, que foi preservado.
- **Não verificado:** a notificação do Windows (depende de permissão do navegador) e os motores reais.

## Fase 2 do plano de melhorias (0.7.0) — produção simultânea
- Narração e imagens andam em paralelo no fluxo. Legendas, montagem e capa rodam junto com a placa.
- Fila visível em "Ao vivo", com cancelar e passar na frente. Lote na lista de vídeos. "Aprovar e continuar".
- Dados em SQLite. Medido com 200 vídeos: gravar um vídeo caiu de 334 ms (JSON) para 3 ms; a lista, de 204 para 50 ms.
- **Verificado na tela:** lote, agrupamento por motor, refazer com geração em curso, montagem real junto com imagens
  falsas, conversão de dados da 0.6.0 e retomada da fila depois de encerrar o servidor à força.
- **Não testado com Flux, LTX, Voice Studio e Whisper reais.** Na RTX 5060 Ti, conferir memória RAM com uma montagem
  rodando junto com imagens. Se faltar, usar `ESTUDIO_SIMULTANEAS=1`.

## Fase 1 do plano de melhorias (0.6.0) — pipeline ligado e prévias
- Imagens, áudio, legendas e vídeo aparecem e tocam na tela, um a um, conforme ficam prontos.
- Refazer só uma cena ou um bloco, pedir 3 variações e escolher a tomada.
- Montagem com o render aprovado do pipeline, animação (LTX), capa e medição de qualidade da voz.
- Importação: as 6 séries do repositório no formato atual (10 partes) foram lidas e as cenas casam com a narração.
- **Verificado de verdade:** montagem real (render do pipeline) e capa, com imagens e voz falsas, até o vídeo tocar na tela.
- **Não testado:** Flux, LTX e as vozes do pipeline reais; importação com as imagens e áudios (não estão no git);
  câmera "Profundidade"; legendas com o faster-whisper real depois da mudança para tempo por palavra.
- Limites: ao refazer, a novela sai só na voz do narrador; séries com som ambiente montam sem ele.

## Fase 0 do plano de melhorias (0.5.0) — base corrigida
- O fluxo passa da 2ª etapa: roteiro escrito à mão na tela, e editor simples de cenas e prompts.
- Corrigidos: geração duplicada ao repetir, gerações fantasma após reinício, tela parada após reinício, Flux sem
  tempo limite, narração fora da trava da placa, caminhos fixos em `D:\`.
- Modo demonstração percorrido na tela, de Ideia a Montagem, numa máquina sem os modelos.
- **Não testado com Flux e Voice Studio reais.** Testar na máquina da RTX 5060 Ti: narração e imagens em sequência,
  e narração do painel com o pipeline rodando ao mesmo tempo.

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
- Persistência em SQLite, recarrega após reinício.
- SSE tipado com eventos `video.atualizado`, `geracao.criada`, `geracao.progresso`, `geracao.fim`, `erro.novo`.
- Leitura real de GPU (nvidia-smi) e do Voice Studio (porta 3900).
- Front com rotas: Ao vivo, Aprovar (`/fila`), Vídeos, Vídeo, Estilos, Erros.
- Testes: **141 passando** (`pytest`, 0.9.0). Lint do backend: ruff limpo até a 0.4.0, **não rodado desde a 0.5.0**. Build do front: **ok**.
- Teste ponta a ponta com servidor real: criar, bloqueio, aprovar, gerar com erro explícito, SSE, SPA.

## Não feito (próximas fases)
- Roteiro por IA (`claude`) e IP-Adapter. Vozes por personagem e som ambiente na montagem.
- Narradores, Biblioteca, Áudios, Agenda, Publicações, Redes, Monetização, Agentes, Integrações, Configurações.
- Migração de dados do painel antigo (esteira, estúdio, galeria).
- Reprovar e reprocessar via API e UI.
- Telemetria de preview ao vivo (frame do ffmpeg, progresso do Flux).
- Lint do front (não há ESLint configurado) e testes do front (Vitest). Hoje só build.
- Playwright e2e.

## Como rodar
Ver `README.md`.
