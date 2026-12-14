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
│   │   ├── motor_demo.py    motores falsos do modo demonstração
│   │   ├── armazenamento.py JSON versionado (schema 1), escrita atômica
│   │   ├── eventos.py       barramento de eventos tipados → SSE
│   │   ├── motores.py       leituras reais: nvidia-smi, porta do Voice Studio (3900)
│   │   ├── servico.py       regras de negócio (única camada que muda estado)
│   │   └── main.py         rotas HTTP, SSE, fallback do SPA
│   └── tests/               pytest (regras, API, motores)
├── frontend/           Vite + React 18 + react-router
│   └── src/
│       ├── eventos.jsx      conexão SSE única + contador de versão
│       ├── useApi.js        carrega recurso e recarrega ao receber evento
│       ├── api.js           cliente HTTP com erro tipado
│       ├── rotulos.js       nomes em português e tons de status
│       ├── componentes.jsx  StatusBadge, StageRail, estados vazio/erro/carregando
│       ├── editores.jsx     edição do texto da narração e das cenas
│       └── paginas/         Inicio, Videos, Video, Fila, Erros
└── dados/estudio.json  dados (criado na primeira escrita; fora do git)
```

## Fluxo de uma geração
1. UI chama `POST /api/videos/{id}/etapas/{etapa}/gerar`.
2. `servico.gerar` valida (bloqueio, já ativa → 409), cria `Geracao` em `na_fila`.
3. Chama o motor registrado. Se o motor não pode iniciar, a geração vira `erro` com a mensagem.
4. Motor reporta via `registrar_progresso` / `concluir_geracao` (heartbeat e %).
5. Cada mudança publica evento no barramento; o SSE (`/eventos`) entrega; o front recarrega.

## Derivação de status de etapa
Ordem de avaliação (primeira regra que casa vence):
pulada → aprovada → bloqueada (anterior não concluída) → gerações ativas (fila/gerando/travada por SLA ou heartbeat)
→ erro (última geração falhou) → aguardando aprovação (todas as cenas prontas) → pronta.
Limiares em `dominio.py`: heartbeat vivo 30 s, morto 300 s, SLA de fila 1800 s.
Na fila, só vira travada se passar do SLA **e** o motor parar de dar sinal: esperar a placa é normal.
Etapa manual ignora gerações antigas. Roteiro é manual enquanto o motor `claude` não estiver conectado.

## Placa de vídeo
Um trabalho por vez, pela trava `gpu.lock` compartilhada com `estudio.gpu`. A narração segura a trava do primeiro
ao último bloco; o residente do Flux a pega a cada imagem. Antes de narrar, o painel descarrega o Flux da memória.

## Rotas
| Método | Caminho | Função |
|---|---|---|
| GET | /api/config | modo demonstração ligado ou não |
| GET | /api/estado | snapshot: contagem por status, gerações ativas, GPU, Voice Studio |
| GET/POST | /api/videos | listar (filtros) / criar |
| GET/PATCH | /api/videos/{id} | detalhe / editar (título, formatos, narrador, arquivado) |
| POST | /api/videos/{id}/etapas/{etapa}/gerar · aprovar · pular | ações da etapa |
| GET | /api/geracoes?ativas=true | gerações |
| POST | /api/geracoes/{id}/cancelar | cancelar geração ativa |
| GET | /api/fila-aprovacao | o que espera o João |
| GET | /api/erros | gerações com erro |
| GET | /eventos | SSE com eventos tipados; `ressincronizar` manda a tela recarregar tudo |
| GET | /* | build do front (fallback para index.html) |
