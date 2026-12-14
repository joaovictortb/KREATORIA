# Arquitetura

## Estrutura
```
estudio-reencontro/
├── backend/            FastAPI + Pydantic v2 (Python 3.14)
│   ├── app/
│   │   ├── dominio.py       modelo canônico, enums, derivação de status (funções puras)
│   │   ├── config.py        caminhos e serviços externos (variáveis de ambiente)
│   │   ├── contexto.py      o que cada motor recebe; sinal de vida
│   │   ├── trava_gpu.py     trava da placa, a mesma do pipeline
│   │   ├── producao.py      alvos, tomadas, escolha e o que está desatualizado (funções puras)
│   │   ├── montagem.py      encaixa cenas na narração e prepara a pasta para o render
│   │   ├── estilos.py      modelos de estilo e regras de aplicar
│   │   ├── amostra.py      quadros de exemplo feitos pelo render, guardados em dados/amostras
│   │   ├── pipeline.py      acesso aos módulos leves do pipeline (alinhar, revisao_voz, serie)
│   │   ├── processo.py      subprocessos do pipeline: saída ao vivo, cancelamento, tempo limite
│   │   ├── importacao.py    traz séries prontas do pipeline
│   │   ├── motor_narrador.py, motor_video.py   narração do pipeline; animação, montagem e capa
│   │   ├── motor_demo.py    motores falsos do modo demonstração
│   │   ├── armazenamento.py SQLite, um registro por vídeo e por geração; converte o JSON antigo
│   │   ├── fila.py          o que roda agora em cada recurso e quem vem depois
│   │   ├── eventos.py       barramento de eventos tipados → SSE
│   │   ├── motores.py       leituras reais: nvidia-smi, porta do Voice Studio (3900)
│   │   ├── servico.py       regras de negócio (única camada que muda estado)
│   │   └── main.py         rotas HTTP, SSE, fallback do SPA
│   ├── pontes/              scripts que rodam com o Python do pipeline (narrar, montar, amostra, visual)
│   └── tests/               pytest (regras, API, motores)
├── frontend/           Vite + React 18 + react-router
│   └── src/
│       ├── eventos.jsx      conexão SSE única; cada componente ouve o que lhe interessa
│       ├── useApi.js        carrega recurso e recarrega só com evento que o afeta
│       ├── painel.jsx       contadores, produção e avisos, comuns a todas as páginas
│       ├── estilos.jsx      escolha e aplicação de estilos
│       ├── etapa.jsx        situação, ações e material de uma etapa; atalhos de teclado
│       ├── api.js           cliente HTTP com erro tipado
│       ├── rotulos.js       nomes em português e tons de status
│       ├── componentes.jsx  StatusBadge, StageRail, Frentes, Progresso, estados vazio/erro/carregando
│       ├── editores.jsx     edição do texto da narração e das cenas
│       ├── producao.jsx     fila da placa e do processador ao vivo
│       ├── materiais.jsx    prévias, tomadas e refazer por item
│       └── paginas/         Inicio, Aprovacao, Videos, Video, Estilos, Erros
└── dados/estudio.db    dados (criado na primeira escrita; fora do git)
```

## Fluxo de uma geração
1. UI chama `POST /api/videos/{id}/etapas/{etapa}/gerar`.
2. `servico.gerar` valida (bloqueio, item já a caminho → 409), cria `Geracao` em `na_fila`.
3. A geração entra na `Fila`, que chama o motor quando o recurso dele tem vaga. Falha ao iniciar vira `erro`.
4. Motor reporta via `registrar_progresso` / `concluir_geracao` (heartbeat e %).
5. Cada mudança publica evento no barramento e o SSE (`/eventos`) entrega. `geracao.progresso` vem completo e é
   aplicado direto na tela; os outros fazem recarregar só o que mudou. Eventos de fim trazem o nome do vídeo.

## Material: alvos e tomadas
- **Alvo** é o que a etapa precisa entregar: uma cena, um bloco de narração, um formato de vídeo.
- **Tomada** (`Material`) é um arquivo feito para um alvo. Nunca é sobrescrita. Vale a escolhida pelo João ou a mais nova.
- O motor chama `contexto.entregar` a cada arquivo pronto: ele aparece na hora e não se perde se o resto falhar.
- `gerar` sem itens faz só o que falta. Com `{"itens": [...], "variacoes": 1-4}` refaz só aqueles, com outra semente.
- Cada tomada guarda um resumo do que usou (`origem`). Se o texto ou a imagem mudar, ela aparece como desatualizada.
  Em imagens é aviso; em animação, narração, legendas, montagem e capa a etapa volta a ficar pendente.
- `reabrir` desfaz a aprovação da etapa e das seguintes, sem apagar arquivo. O que não mudou é só aprovar de novo.

## Montagem
O painel escreve uma pasta de série temporária e chama `estudio.render_jose` sem alterar o pipeline. A narração
manda: as frases das cenas, na ordem, têm de cobrir o texto dos blocos (pontuação não conta). A tela mostra onde
não casa. O resultado passa por `estudio.qualidade.conferir_video`.

## Etapas em paralelo
`DEPENDE_DE` (`dominio.py`) diz o que cada etapa realmente precisa. Depois do roteiro há dois ramos independentes,
que se encontram na montagem:
```
roteiro ─┬─ cenas ─ personagens ─ imagens ─ animação ─┬─ montagem ─ capa ─ revisão ...
         └─ narração ─ legendas ──────────────────────┘
```
Reabrir uma etapa só desfaz as que dependem dela. A API devolve `frentes` (todas as etapas abertas) e `status_geral`
(a mais urgente). `etapa_atual` é só a primeira aberta, na ordem.

## Fila por recurso
| Recurso | Motores | Ao mesmo tempo |
|---|---|---|
| placa | flux, ltx, voxcpm2 | 1 |
| processador | whisper, ffmpeg, capa | `ESTUDIO_SIMULTANEAS` (2) |

- Trabalhos do mesmo motor passam à frente para não recarregar modelo, no máximo 4 seguidos.
- "Passar na frente" vence o agrupamento, mas não interrompe quem já roda.
- A vaga só abre quando o motor realmente para, mesmo que a geração já esteja cancelada.
- Ao reiniciar, o que esperava a vez volta para a fila; o que estava no meio vira erro, para repetir à mão.
- `aprovar` com `{"continuar": true}` e `POST /api/producao` põem na fila o que está liberado. Nada é aprovado sozinho.

## Derivação de status de etapa
Ordem de avaliação (primeira regra que casa vence):
pulada → aprovada → bloqueada (alguma dependência não concluída) → gerações ativas (fila/gerando/travada por SLA ou heartbeat)
→ aguardando aprovação (material para todos os alvos, mesmo que a última tentativa tenha falhado)
→ erro (última geração falhou) → pronta (informa quantos faltam).
Limiares em `dominio.py`: heartbeat vivo 30 s, morto 300 s, SLA de fila 1800 s.
Na fila, só vira travada se passar do SLA **e** o motor parar de dar sinal: esperar a placa é normal.
Etapa manual ignora gerações antigas. Roteiro é manual enquanto o motor `claude` não estiver conectado.

## Placa de vídeo
Um trabalho por vez, pela trava `gpu.lock` compartilhada com `estudio.gpu`. A narração segura a trava do primeiro
ao último bloco; o residente do Flux a pega a cada imagem. Antes de narrar, o painel descarrega o Flux da memória.
Dentro do painel quem decide a vez é a fila; a trava em arquivo serve para dividir a placa com o pipeline.

## Rotas
| Método | Caminho | Função |
|---|---|---|
| GET | /api/config | modo demonstração ligado ou não |
| GET | /api/estado | snapshot: contagem por status, gerações ativas, GPU, Voice Studio |
| GET/POST | /api/videos | listar (filtros) / criar |
| GET/PATCH | /api/videos/{id} | detalhe / editar (título, formatos, narrador, arquivado) |
| PUT | /api/videos/{id}/cenas | cenas (o `id` da cena é estável; `n` é só a ordem) |
| POST | /api/videos/{id}/etapas/{etapa}/gerar · aprovar · pular · reabrir · escolher | ações da etapa |
| GET | /api/materiais/{id} | arquivo de uma tomada |
| GET | /api/narradores | vozes do pipeline |
| GET/POST | /api/importacao | séries do pipeline / importar uma |
| GET | /api/geracoes?ativas=true | gerações |
| POST | /api/geracoes/{id}/cancelar | cancelar geração ativa |
| POST | /api/geracoes/{id}/priorizar | passar na frente |
| GET/POST | /api/producao | fila de cada recurso / gerar o que falta em vários vídeos |
| GET | /api/fila-aprovacao | o que espera o João |
| GET | /api/erros | etapas paradas por erro (`?todos=true`: histórico) |
| GET, POST | /api/estilos | lista (com uso) e criação; PUT e DELETE em `/api/estilos/{id}` |
| POST | /api/estilos/{id}/aplicar | copia o estilo para os vídeos pedidos |
| POST | /api/amostras | três quadros de um visual, feitos pelo render |
| GET | /api/resumo | contadores da barra lateral, sem ler o hardware |
| GET | /api/maquina | placa e Voice Studio (lido a cada 5 s na tela inicial) |
| GET | /eventos | SSE com eventos tipados; `ressincronizar` manda a tela recarregar tudo |
| GET | /* | build do front (fallback para index.html) |
