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
│   │   ├── pipeline.py      acesso aos módulos leves do pipeline (alinhar, revisao_voz, serie)
│   │   ├── processo.py      subprocessos do pipeline: saída ao vivo, cancelamento, tempo limite
│   │   ├── importacao.py    traz séries prontas do pipeline
│   │   ├── motor_narrador.py, motor_video.py   narração do pipeline; animação, montagem e capa
│   │   ├── motor_demo.py    motores falsos do modo demonstração
│   │   ├── armazenamento.py JSON versionado (schema 1), escrita atômica
│   │   ├── eventos.py       barramento de eventos tipados → SSE
│   │   ├── motores.py       leituras reais: nvidia-smi, porta do Voice Studio (3900)
│   │   ├── servico.py       regras de negócio (única camada que muda estado)
│   │   └── main.py         rotas HTTP, SSE, fallback do SPA
│   ├── pontes/              scripts que rodam com o Python do pipeline (narrar, montar)
│   └── tests/               pytest (regras, API, motores)
├── frontend/           Vite + React 18 + react-router
│   └── src/
│       ├── eventos.jsx      conexão SSE única + contador de versão
│       ├── useApi.js        carrega recurso e recarrega ao receber evento
│       ├── api.js           cliente HTTP com erro tipado
│       ├── rotulos.js       nomes em português e tons de status
│       ├── componentes.jsx  StatusBadge, StageRail, estados vazio/erro/carregando
│       ├── editores.jsx     edição do texto da narração e das cenas
│       ├── materiais.jsx    prévias, tomadas e refazer por item
│       └── paginas/         Inicio, Videos, Video, Fila, Erros
└── dados/estudio.json  dados (criado na primeira escrita; fora do git)
```

## Fluxo de uma geração
1. UI chama `POST /api/videos/{id}/etapas/{etapa}/gerar`.
2. `servico.gerar` valida (bloqueio, já ativa → 409), cria `Geracao` em `na_fila`.
3. Chama o motor registrado. Se o motor não pode iniciar, a geração vira `erro` com a mensagem.
4. Motor reporta via `registrar_progresso` / `concluir_geracao` (heartbeat e %).
5. Cada mudança publica evento no barramento; o SSE (`/eventos`) entrega; o front recarrega.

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

## Derivação de status de etapa
Ordem de avaliação (primeira regra que casa vence):
pulada → aprovada → bloqueada (anterior não concluída) → gerações ativas (fila/gerando/travada por SLA ou heartbeat)
→ aguardando aprovação (material para todos os alvos, mesmo que a última tentativa tenha falhado)
→ erro (última geração falhou) → pronta (informa quantos faltam).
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
| PUT | /api/videos/{id}/cenas | cenas (o `id` da cena é estável; `n` é só a ordem) |
| POST | /api/videos/{id}/etapas/{etapa}/gerar · aprovar · pular · reabrir · escolher | ações da etapa |
| GET | /api/materiais/{id} | arquivo de uma tomada |
| GET | /api/narradores | vozes do pipeline |
| GET/POST | /api/importacao | séries do pipeline / importar uma |
| GET | /api/geracoes?ativas=true | gerações |
| POST | /api/geracoes/{id}/cancelar | cancelar geração ativa |
| GET | /api/fila-aprovacao | o que espera o João |
| GET | /api/erros | gerações com erro |
| GET | /eventos | SSE com eventos tipados; `ressincronizar` manda a tela recarregar tudo |
| GET | /* | build do front (fallback para index.html) |
