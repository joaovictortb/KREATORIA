# Decisões técnicas

**D-1 · Projeto novo em vez de reaproveitar `painel-agentes`.** O painel antigo é um monitor de processos
(http.server, sem rotas de estúdio). O modelo pedido (vídeos, etapas, gerações) não existe nele. Reaproveitar
exigiria reescrever o núcleo de qualquer forma.

**D-2 · Persistência em JSON versionado, não SQLite/SQLModel.** Volume pequeno (dezenas de vídeos), um único
processo, escrita atômica (`.tmp` + `os.replace`). Troca para SQLite fica como opção se o volume crescer.

**D-3 · Status derivado, nunca gravado.** O registro guarda só fatos (aprovação, pulo). Evita os status
contraditórios que o diagnóstico anterior encontrou.

**D-4 · Regra "travada" com ajuste.** O prompt original definia, na regra (c), "etapa anterior aprovada e
nenhum job criado → travada". Isso marcaria toda etapa aguardando início como travada. Implementei como
`pronta_para_iniciar`. Se o João quiser outra semântica, muda em `dominio.derivar_situacao`.

**D-5 · Motores não conectados falham de forma explícita.** `MotorNaoConectado` faz a geração virar `erro`
com a mensagem "ainda não está conectado". Nada é simulado. Os workers reais (Flux, VoxCPM2, whisper, ffmpeg)
ainda não existem neste projeto.

**D-6 · SSE com barramento próprio e reconexão por `Last-Event-ID`.** Histórico limitado a 500 eventos.
O front usa um único `EventSource` e agrupa rajadas em 300 ms.

**D-7 · Sem TanStack Query nesta fase.** `useApi` com SSE cobre o caso atual com menos dependências.
Reavaliar quando houver mutações concorrentes e cache a gerenciar.

**D-8 · Escuta só em 127.0.0.1.** Painel é local; nenhum endpoint é exposto na rede.

**D-9 · Fallback do SPA em código, não `StaticFiles`.** Rotas como `/videos/x/1` precisam devolver o
`index.html` (F5 e deep link). `/api/*` desconhecida devolve 404 JSON.

**D-10 · Narração chama o Voice Studio por HTTP, não importa o código dele.** O Voice Studio é um serviço
separado (uvicorn na 3900, venv próprio). Acoplar pelo HTTP mantém os dois independentes; o contrato usado é
`POST /generate` (campos `text`, `engine=voxcpm2`, `profile_id`), com resposta WAV.

**D-11 · Narrador = id de perfil do Voice Studio.** `Video.narrador_id` guarda o `id` do perfil. Hoje o único
perfil existente é o "Demo Voice" (`demo0001`). Os narradores do painel antigo não estão no Voice Studio atual.

**D-12 · Geração OK deixa a etapa aguardando aprovação.** Antes, OK sem cenas virava "pronta" e não dava para
aprovar. Agora, qualquer geração concluída com sucesso fica aguardando o OK do João.

**D-13 · Um retry em 503.** O Voice Studio responde 503 enquanto carrega o modelo. Uma retentativa após 30 s;
depois disso, a geração vira erro com a mensagem do serviço.

**D-14 · Whisper em CPU (int8).** Não disputa VRAM com VoxCPM2 nem Flux. Modelo `base` já existe em `shared/whisper`.

**D-15 · Áudio do Whisper lido com `wave` + numpy, não com PyAV.** O faster-whisper 1.2.1 usa `metadata_errors`,
que o PyAV instalado (19.x) não aceita. Ler o WAV direto evita a dependência. Conversão 48 kHz → 16 kHz por média de grupos.

**D-16 · Flux como motor de imagens (padrão).** `MotorFlux` envia pedidos ao processo residente `estudio.flux_residente`
(protocolo JSON por linha, stdin/stdout, UTF-8 forçado no filho). O residente mantém o modelo carregado entre cenas.
Testado com processo falso (7 testes). Substitui o SDXL, que não rodava por memória.

**D-17 · Não contornar o safetensors/torch por mais tentativas.** Foram quatro caminhos com SDXL e todos falharam por
memória comprometida. Código SDXL removido; o caminho de imagem é o Flux.

**D-18 · Roteiro é manual enquanto não houver IA conectada.** Antes, a etapa só oferecia "Gerar", que sempre falhava,
e nenhum vídeo passava dali. Agora pede o texto da narração e a aprovação. Conectar o motor `claude` volta a usá-lo.

**D-19 · Motor manda sinal de vida enquanto trabalha ou espera.** O heartbeat só vinha entre blocos, e um bloco de voz
leva até ~350 s (limite: 300 s). O sinal fica só em memória. Motor preso termina pelo próprio tempo limite e vira erro.

**D-20 · Mesma trava de placa do pipeline, reimplementada no backend.** Importar `estudio.gpu` traria dependências e só
funciona em Windows. O contrato é o arquivo `gpu.lock` (1º byte) e `gpu.lock.json`. Mudou lá, muda aqui.

**D-21 · Modo demonstração explícito.** Exceção consciente à D-5, para desenvolver sem GPU: só com `ESTUDIO_DEMO=1`,
com aviso fixo na tela e em pasta de dados separada.

**D-22 · Ids do SSE começam no relógio (ms).** Recomeçar do zero a cada reinício fazia o navegador, com um id maior,
ignorar os eventos novos. Quando o histórico não alcança, o servidor manda `ressincronizar`.

**D-23 · Tomadas nunca são sobrescritas.** Cada geração acrescenta. Refazer é seguro porque a anterior continua a um
clique. Custo: disco. Não há limpeza automática ainda.

**D-24 · A montagem usa o render do pipeline, sem copiar nem alterar.** O visual é o aprovado pelo João. O painel só
monta a pasta que `estudio.render_jose` espera. Mudou o render, o painel acompanha.

**D-25 · Voz da lista usa a receita de `estudio.narracao`.** Ela confere a fala no Whisper, ajusta o tom e põe os
respiros. Sem voz escolhida, continua a chamada direta ao Voice Studio, com qualidade não conferida.

**D-26 · Cena tem id próprio.** O número é só a ordem. Com a imagem presa ao número, remover a cena 2 trocava todas as
seguintes.

**D-27 · Importar copia e nunca altera vídeo existente.** Só entra como aprovado o que o pipeline prova: texto pronto,
`imagens_aprovadas.txt` ou `publicado.json`.

**D-28 · Etapas dependem do que usam, não da ordem na tela.** A narração só precisa do roteiro; esperar as imagens
deixava a placa parada entre uma aprovação e outra.

**D-29 · Uma fila só para a placa.** Só com a trava em arquivo, imagens e narração juntas se revezariam a cada imagem, e
cada troca descarrega e recarrega modelos de ~15 GB. A fila termina um trabalho antes de começar outro.

**D-30 · SQLite no lugar do JSON único.** Cada passo de progresso regravava todos os vídeos. O banco guarda o mesmo
modelo, um registro por vídeo. O JSON antigo não é apagado, mas também não é mais atualizado.

**D-31 · Nada se aprova sozinho.** Lote e "Aprovar e continuar" só geram o que já está liberado. O olho do João continua
em cada etapa.

**D-32 · Progresso não recarrega a tela.** Cada passo fazia todas as páginas relerem tudo, inclusive o `nvidia-smi`.
Agora o evento traz o dado pronto, e só mudança de situação pede leitura.

**D-33 · Tempo é medido, não previsto.** A tela mostra quanto passou e a mediana por item das últimas 20 gerações do
motor. Com menos de 3, "não medido". "Faltam X min" seria estimativa, proibida pelo projeto.

**D-34 · Erro resolvido sai da lista.** Contar falhas antigas para sempre fazia o número perder o sentido. O histórico
continua acessível.

**D-35 · Estilo é cópia, não ligação.** Aplicar copia os valores para o vídeo. Editar ou apagar o modelo não muda vídeo
nenhum; a página mostra quantos estão diferentes e oferece aplicar de novo. Nada é refeito nem reaberto sozinho.

**D-36 · O render aprovado não é editado.** `pontes/visual.py` troca constantes e fontes do `render_jose` só no processo
da montagem. Com o visual padrão, nem isso acontece. Um teste roda contra o módulo real e acusa se ele mudar.

**D-37 · O estilo substitui o final do prompt.** Os prompts do pipeline terminam em "epic biblical oil painting…".
Somar outro estilo daria ordens contrárias ao modelo, então esse final sai quando o estilo define a pintura.
