# Changelog

## 0.9.0 — Fase 4: modelos de estilo
- Página "Estilos": três prontos, e os seus (duplicar, editar, apagar). Um estilo guarda pintura, cores, letra,
  tamanho da legenda, passagem entre cenas, volume da música, câmera, pausa entre blocos e, se quiser, a voz.
- Amostra de cada estilo feita pelo render de verdade (três quadros, cerca de 5 s na primeira vez).
- Aplicar em um vídeo ou em vários de uma vez, com aviso do que ficou com a aparência anterior.
- Parte nova de uma série começa com o estilo e a voz da parte anterior.
- 141 testes de backend. Estilos de pintura não testados com o Flux real.

## 0.8.0 — Fase 3: tempo real e telas novas
- Tela "Aprovar" com o material na frente e atalhos A, J e K.
- Barra lateral com contadores e produção; avisos na tela e, se ligado, no Windows.
- Vídeos em quadro (precisa de você, em produção, pronto, concluído) ou lista.
- Etapas agrupadas em Texto, Imagem, Voz e Final.
- Imagem ampliada com navegação, tomadas e refazer.
- Tempo decorrido e tempo medido por item.
- Erros: só os pendentes, com "Repetir"; histórico à parte.
- Progresso aplicado direto na tela, sem reler a API.
- "Pular etapa" também inicia o que ela libera.
- 125 testes de backend. Não testado com os motores reais.

## 0.7.0 — Fase 2: produção simultânea
- Narração e imagens liberadas ao mesmo tempo, logo depois do roteiro e das cenas.
- Fila por recurso: placa (um por vez) e processador (dois por vez), vista e controlada em "Ao vivo".
- Gerar o que falta em vários vídeos de uma vez. "Aprovar e continuar" já começa a etapa seguinte.
- Refazer uma cena enquanto as outras ainda saem.
- A fila sobrevive ao reinício do painel.
- Dados em SQLite, com conversão automática do `estudio.json`.
- A etapa aberta fica no endereço da página: F5 e links da fila caem no lugar certo.
- Os testes não abrem mais os dados reais.
- 119 testes de backend. Não testado com os motores reais.

## 0.6.0 — Fase 1: pipeline ligado e prévias
- Prévia de imagens, áudios, legendas, clipes, vídeo e capa; cada arquivo aparece assim que fica pronto.
- Refazer só uma cena ou bloco, 3 variações de imagem e escolha da tomada.
- Falha no meio não perde o que já saiu: "Repetir" faz só o que falta.
- Motores de montagem (render do pipeline), animação (LTX) e capa. Narração com as vozes do pipeline.
- Conferência da voz e do vídeo montado na própria tela.
- Reabrir etapa, aviso de material desatualizado e de cena que não casa com a narração.
- Importar séries prontas do pipeline. Dados da 0.5.0 são convertidos ao abrir.
- 100 testes de backend. Não testado com Flux, LTX e vozes reais.

## 0.5.0 — Fase 0: fluxo destravado e base corrigida
- Roteiro manual e editores de narração e cenas na página do vídeo.
- Correção: "Repetir" numa etapa travada cancela a geração anterior (antes ficavam duas).
- Correção: bloco de voz longo ou espera pela placa não aparece mais como travado.
- Correção: gerações ativas no momento do reinício viram erro com mensagem clara.
- Correção: a tela volta a se atualizar sozinha depois de reiniciar o backend.
- Correção: Flux que não responde em 900 s é encerrado; o tempo de espera pela placa não conta.
- Correção: narração usa a trava da placa e descarrega o Flux antes.
- Configuração por variáveis de ambiente e modo demonstração (`ESTUDIO_DEMO=1`).
- 76 testes de backend. Não testado com Flux e Voice Studio reais.

## 0.4.0 — imagens via Flux (código; execução real pendente)
- Motor Flux (`motor_flux.py`) via processo residente, cenas com prompt (`PUT /api/videos/{id}/cenas`).
- Motor SDXL removido (`motor_imagem.py`). Fix: filho do residente força UTF-8 (`PYTHONIOENCODING`).
- 62 testes de backend; ruff limpo.
- Execução real não feita: falta memória (ver PROJECT_STATUS).

## 0.3.0 — legendas
- Motor de legendas (faster-whisper) ligado; SRT e JSON por bloco.
- Correção: download de SRT/JSON agora com tipo de conteúdo certo (antes vinha como audio/wav).
- Correção: numeração do SRT sem buracos.
- 52 testes de backend; ruff limpo; teste real pela API.

## 0.2.0 — narração
- Motor VoxCPM2 (`motor_voz.py`) ligado ao Voice Studio; blocos de narração no vídeo.
- Download dos WAVs por geração; geração OK fica aguardando aprovação.
- 42 testes de backend; ruff limpo.
- Teste real pela API: narração gerada com o Demo Voice, aprovada e baixada.

## 0.1.0 — 14/12/2026
- Projeto criado do zero: backend FastAPI e frontend Vite/React.
- Modelo canônico de vídeo, etapa e geração; derivação de status.
- API de vídeos, etapas, gerações, fila de aprovação e erros; SSE tipado.
- Leitura real de GPU e Voice Studio.
- Interface com rotas reais (deep link e F5 funcionam).
- 31 testes de backend; ruff limpo; build do front.
