# meta-publisher

CLI Node (>=18, sem dependências) para publicar no Instagram @reencontroemfamilia e na Página "Reencontro em Família Fé e Lar" via Graph API oficial.

## Segredos (só no Cofre)
Variáveis, passadas ao `run_code` em `keys`: `META_PAGE_TOKEN` (token de Página de longa duração), `IG_USER_ID`, `PAGE_ID`. Opcional: `META_GRAPH_VERSION` (padrão v21.0). Nada disso vai em código ou chat.

## Uso (a partir desta pasta)
```
node meta.mjs check
node meta.mjs image    --url https://.../a.jpg --caption "texto"
node meta.mjs carousel --urls https://a.jpg,https://b.jpg --caption "texto"
node meta.mjs reel     --url https://.../v.mp4 --caption "texto" [--cover https://...]
node meta.mjs story    --url https://.../a.jpg [--video]
node meta.mjs page     --message "texto" [--photo URL | --link URL] [--at 2026-12-05T09:00:00-03:00]
node meta.mjs status <id>      # status de container/mídia
node meta.mjs limit            # uso da cota de 100 posts/24h
node meta.mjs insights [mediaId|page]
node meta.mjs queue-add --type image --at 2026-12-05T09:00:00-03:00 --url ... --caption ...
node meta.mjs queue-run        # publica o que venceu (rotina a cada 10 min)
```
- As URLs de mídia precisam ser **públicas** (a Meta baixa o arquivo). Reel: MP4/H.264, 9:16.
- Fluxo: cria container → espera `FINISHED` → `media_publish`. Retry com backoff em erros transitórios; checa a cota antes de publicar.
- Agendar: Página usa agendamento nativo (`--at`, 10 min a 30 dias). Instagram não tem agendamento na API, então usa a fila local (`queue.json`) + `queue-run`.
- Saída: JSON `{ok,result}`; em erro, exit code 2 e `{ok:false,error,code}`.
- Teste: `node --test meta.test.mjs`

## Instruções para @publisher
1. Publique sempre por esta CLI. Rode com `keys: ["META_PAGE_TOKEN","IG_USER_ID","PAGE_ID"]`.
2. Se sair com exit 2 (ex.: code 190 = token expirado, ou falha repetida), **não insista**: avise o João no canal e publique pelo navegador (fallback).
3. Antes do 1º uso, rode `check` e `limit`. Só ligue o automático depois do post de teste aprovado pelo João.

## Passo a passo no painel Meta (para o João)
1. Entre em developers.facebook.com com o Facebook que administra a Página → **Meus apps → Criar app** → caso de uso "Outro" → tipo **Business**. Nome: ex. "Reencontro Publisher".
2. No app, **Adicionar produto**: *Instagram Graph API* (e Facebook Login for Business, se pedir).
3. Confirme que o Instagram @reencontroemfamilia é conta **Profissional** e está **vinculado à Página** (Página → Configurações → Contas vinculadas → Instagram).
4. Abra **Ferramentas → Graph API Explorer**, escolha seu app, "Obter token de acesso de usuário" e marque as permissões: `instagram_basic`, `instagram_content_publish`, `pages_manage_posts`, `pages_read_engagement`, `pages_show_list`, `business_management`. Autorize selecionando a Página e o Instagram.
5. Modo **Desenvolvimento** basta (a conta é sua, sem App Review). Seu usuário deve ser administrador do app.
6. Token de longa duração: em **Ferramentas → Depurador de token**, clique em *Estender token de acesso* (vira ~60 dias). Depois, no Explorer, chame `GET /me/accounts` com esse token: o `access_token` da Página retornado **não expira**. Esse é o `META_PAGE_TOKEN`.
7. Ids: `PAGE_ID` = `id` da Página em `/me/accounts`; `IG_USER_ID` = `GET /{PAGE_ID}?fields=instagram_business_account` → `id`.
8. Envie os três valores apenas pelo cartão privado do Cofre que eu abrir (nunca no chat).
