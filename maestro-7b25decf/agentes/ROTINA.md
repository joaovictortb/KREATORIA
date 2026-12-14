# Rotina dos agentes (Claude orquestra) — criada 10/12/2026

Canais: YouTube Reencontro em Família + Página FB "Reencontro em Família Fé e Lar". Postagem via Claude in Chrome.
Estúdio: D:\agentes\os-xilas\studio-1445b283\reencontro (python -m estudio ...). Padrão de vídeo = formato José/Rute.

| Agente | Horário | Faz | Saída |
|---|---|---|---|
| Produção | 09:07 | próxima parte da série (ou nova série de cenas humanas), revisa imagens, produz, posta YT+FB | serie/pN/publicado.json + POSTAGEM_HOJE_<data>.md |
| Imagem | 11:13 e 19:17 | 1 post de imagem (aquarela + frase de fé grande + "Amém!"), arte própria, versículo na legenda, rótulo IA | posts_imagem/<data>/ |
| Comentários | 10:23 e 20:43 | lê comentários YT+FB, escreve sugestões de resposta. NUNCA posta: João revisa SEMPRE | comentarios/<data>.md |
| Métricas + relatório | 21:47 | views/curtidas/seguidores por post, o que funcionou, ajuste de tema/horário, resumo curto ao João | relatorios/<data>.md |

Regras: nunca digitar senha/2FA (João faz login); nunca responder comentário sem aprovação; uma tarefa de GPU por vez; não postar se conferência falhar — avisar.
Limite: tarefas vivem na sessão do Claude Code aberta no Cursor (expiram em 30 dias ou ao fechar a sessão).

Fila de testes (1 variável por vez para medir 48 h): (1) Filho Pródigo = formato 1min30 + gancho, ambiente desligado; (2) vídeo seguinte: liga "ambiente": true (sons, estudio/sons.py; copiar pN/creditos_sons.txt na descrição). Ver FICHA_EXPERIMENTO.
