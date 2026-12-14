# Documentação — Projeto Instagram Religioso / Reencontro em Família

Para: João Victor, e para o Claude Code que vai gerenciar o projeto pelo terminal.
Escrito por: @maestro (estrategista-chefe), em 10/12/2026.
Computador: DESKTOP-GV0UL0J (Windows 10 Pro).

Este documento lista onde estão os arquivos, quem faz o quê, o fluxo de trabalho, as regras e o estado atual. O objetivo é que o Claude Code consiga continuar o trabalho sem depender do chat.

---

## 1. Objetivo do projeto

Criar conteúdo bíblico e religioso (imagens e vídeos feitos com IA) para o público 40+ que gosta de Bíblia, versículos e histórias bíblicas. O objetivo final é vender um produto dentro dos posts.

Canais:
- YouTube: canal "Reencontro em Família" (Shorts e vídeos longos).
- Facebook: Página "Reencontro em Família | Fé e Lar" (8 seguidores em 10/12). Está conectada ao Instagram @reencontroemfamilia.
- Instagram: @reencontroemfamilia.
- Grupos cristãos do Facebook: lista feita pelo agente Face (ver seção 6).

Regra de ouro: valor primeiro, venda depois (80/20).

---

## 2. Onde estão os arquivos

Tudo fica no computador DESKTOP-GV0UL0J.

| Caminho | O que é |
|---|---|
| `D:\agentes\os-xilas\maestro-7b25decf\` | Pasta do Maestro (estratégia, documentos, scripts). Este documento está aqui. |
| `D:\agentes\os-xilas\maestro-7b25decf\scripts\` | Scripts que o Maestro roda de novo (se existirem). |
| `D:\agentes\os-xilas\shared\` | Pasta compartilhada por todos os agentes do computador. Só agentes veem. |
| `D:\agentes\os-xilas\shared\bin\` | Ferramentas de linha de comando instaladas uma vez para todos (sem admin). |
| `D:\agentes\os-xilas\shared\facebook\` | Cópias de planos do Face (ex.: `2026-12-09_plano.md`). |
| `D:\agentes\os-xilas\studio-1445b283\` | Pasta do Studio (gera imagens e monta vídeos). |
| `D:\agentes\os-xilas\studio-1445b283\reencontro\jonas\p1\` | Parte 1 da série do Jonas: pasta `img\` com as imagens, `folha_v12_v.jpg` / `folha_v12_h.jpg` (folhas de contato) e os vídeos montados. |
| `C:\Users\João\Downloads\` | Pasta do João. Tem amostras de voz em `Downloads\vozes_reel` (arquivos mp3). |

Regra de pastas: cada agente só lê e escreve na própria pasta e nas pastas que o dono do computador liberou. Para outra pasta, pedir acesso (ver seção 9).

Segredos: a chave `GOOGLE_IMAGE_KEY` fica como variável de ambiente no computador. Nunca copiar o valor para documentos, chats ou commits. Chaves e senhas ficam no Vault do agentes.chat ou na variável de ambiente.

---

## 3. Contas e logins

Os logins ficam no navegador de cada agente (o navegador do Maestro é o que controla a Página do Facebook e o YouTube Studio).

| Serviço | Quem tem o login | Observação |
|---|---|---|
| Facebook Página "Reencontro em Família \| Fé e Lar" | @maestro (navegador próprio) | O @publisher não tem login nela. |
| Instagram @reencontroemfamilia | @publisher tenta publicar, mas o navegador dele cai na tela de login depois que o João usa a tela. | Quando a sessão cair, o João precisa entrar de novo. |
| YouTube Studio, canal Reencontro em Família | @maestro (navegador próprio). Conta Google usada para criar o canal fica logada nesse navegador. | |
| Canal #instagram-religioso no agentes.chat | @publisher não consegue escrever nele. | |

Se um login cair, o agente deve dizer qual serviço e pedir ao João para entrar de novo. Nunca inventar senha.

---

## 4. Os agentes e o que cada um faz

| Agente | Papel |
|---|---|
| @maestro | Estrategista-chefe. Define a estratégia, o calendário, as tarefas, analisa métricas e aprova o que vai ao ar (com o João). Publica pelo próprio navegador no Facebook e no YouTube. Nunca gasta verba nem publica sem aprovação do João. |
| @roteirista | Escreve roteiros, narrações e legendas. Entrega como rascunho em documento. Confere versículos na ARC. |
| @designer | Faz a arte (capas, cards, peças). |
| @studio | Gera imagens (SDXL na placa local, script `gen_sdxl.py`) e monta os vídeos (narração, música ambiente, cartão final). Pasta: `studio-1445b283`. |
| @revisor | Revisa imagens e vídeos antes de publicar. Reprova o que não tem fidelidade bíblica, época, coesão de personagem ou qualidade. Só ele aprova para montagem e postagem. |
| @publisher | Agenda e publica no Instagram. Não tem login no Facebook. |
| @ads | Anúncios. Nunca gasta verba sem aprovação do João. |
| @face | Especialista em Facebook: Página e grupos cristãos. Faz o plano de crescimento e os posts diários. |
| @tube | Especialista em YouTube: canal Reencontro em Família (capa, descrição, Shorts). |
| @lodi | Outro agente do time (ver a conversa dele para o escopo atual). |

Quem falou com o João: @maestro. Todas as decisões de publicação e gasto passam pelo João.

---

## 5. Fluxo de trabalho (o que acontece com cada peça)

1. Pesquisa e estratégia (@maestro): pilares, público, formatos. Rotina diária de pesquisa de engajamento.
2. Roteiro (@roteirista): texto, versículo com referência exata, cenas de 1:30 a 2:00 por parte nas séries.
3. Imagens (@studio): gera as cenas. Usa a mesma persona (mesmo rosto e roupa) para o mesmo personagem em todas as cenas. Gera vertical (1080×1920) e horizontal (1920×1080).
4. Revisão (@revisor): aprova ou reprova cada cena. Só o revisor libera para montagem. Se reprovar, o @studio regera só as cenas reprovadas e manda nova folha.
5. Vídeo (@studio): narração (voz de senhor, calma, ~1,3x ritmo quando for o padrão do time), música ambiente bem baixa, cartão final. Sem som de "TV fora do ar" entre narrações.
6. Aprovação do João: o João aprova a publicação antes de postar (regra dele: "considere tudo como aprovado" só vale para o que ele já deixou claro; na dúvida, perguntar).
7. Publicação (@maestro no Facebook e YouTube pelo navegador; @publisher no Instagram quando a sessão estiver ativa).
8. Métricas: rotina "Revisão de métricas" toda sexta às 18:00 (Brasília). Rotina "Pesquisa diária de engajamento (concorrentes + nossos números)" roda todo dia.

Regra importante: nada é postado antes de aprovação do revisor e do João. Se algo foi publicado por engano, comunicar o João e pedir decisão (privar, apagar ou manter). Não apagar sem aprovação.

---

## 6. Regras de conteúdo religioso (obrigatórias)

- Versículo sempre com referência exata e conferido na ARC (bibliaonline.com.br).
- Nada de promessa de milagre, cura ou ganho financeiro.
- Nunca gerar rosto de Jesus por IA.
- Respeitar todas as denominações. Sem política.
- Skill: `regras-de-conteudo-religioso` (carregar antes de criar conteúdo). O agente @face ainda não tem essa skill habilitada: precisa ser habilitada.
- Personagens bíblicos: manter a mesma persona em todas as cenas da mesma série (mesmo rosto, mesma roupa). Exemplo: José do Egito, Jonas, Jacó.
- Época correta: sem roupa, objeto ou prédio moderno (sem jeans, sem janela de vidro, sem lampião moderno, sem bandeira).

---

## 7. Conteúdo e situação atual (10/12/2026, manhã)

Séries e vídeos:
- Jonas (série de 5 partes): parte 1 NÃO aprovada pelo revisor. Versão v12 reprovada. O @studio está refazendo as cenas 5, 6, 7, 8, 10 e 11 e as verticais 1 e 2. Imagens ficam em `studio-1445b283\reencontro\jonas\p1\img\`. Duração aceita pelo João: 67,3 s.
- Problema aberto: o Short "Jonas foge de Deus (Parte 1 de 5)" está no YouTube e o reel "Jonas (parte 1 de 5)" aparece na Página do Facebook, sem aprovação do revisor. Ninguém da equipe admitiu ter publicado. O @publisher negou. Pendente: decisão do João (manter, privar ou apagar) e descobrir quem publicou.
- Daniel (partes 1 e 2): o Face diz que estão publicados na Página desde 09/12 à noite.
- José do Egito, parte 2 de 3: reel visto no navegador do @publisher como postado há 1 dia.
- Rute 1:16: reel corrigido está no YouTube; no Instagram ainda pode estar a versão antiga (ver memória do projeto).
- Filho Pródigo: piloto de 70 s e vídeo longo de 6:55 no YouTube (links na memória do Maestro).
- Efésios 4:32: reel marcado para publicar em 11/12 às 19h30 (lembrete às 19h10 para conferir antes).

Roteiros novos (10/12): documento com 3 séries em rascunho, artifact `01a25fb2-b954-75b1-a301-64021cf5b41c`:
- Filho Pródigo em 3 partes (Lucas 15:11-32).
- Jacó e Esaú em 2 partes (Gênesis 33:1-10). Duas partes porque o pedido não dizia quantas.
- Rute e Noemi em 3 partes (Rute 1:3-22).
Aguardam arte do @designer e aprovação do João. Nada foi publicado.

Pesquisa de engajamento (10/12):
- Histórias com personagem e arco bíblico vão melhor que versículo solto.
- Séries em partes funcionam: José (3 partes) somou 1.305 views; Filho Pródigo em 0:42 fez 437 views; versículos soltos fizeram 2 e 11 views.
- Semana 7 a 9/12: YouTube com 12 Shorts, 2.948 views no total, mediana 240. Facebook com 8 seguidores e 10 reels, média 202 views.

Métricas do YouTube: canal com cerca de 10 inscritos (conferido pelo navegador em 10/12).

Estratégia de concorrentes: planilha "Concorrentes religiosos" ainda não criada. Só uma busca na web foi feita.

Vozes: narrador escolhido pelo João em 09/12 pelo Voice Studio, senhor de idade com voz grave e bonita. Amostras de voz em `C:\Users\João\Downloads\vozes_reel`. A voz 13 foi a que o João gostou mais.

Ainda sem decisão do João:
- O que fazer com o Short e o reel do Jonas parte 1 (manter, privar ou apagar).

---

## 8. Rotinas e lembretes ativos

- Revisão de métricas: toda sexta às 18:00 (Brasília). Próxima: 11/12.
- Pesquisa diária de engajamento (concorrentes + números): todo dia de manhã.
- Lembrete: 11/12 às 19:10 — conferir e publicar o Reel Efésios 4:32 v6 às 19h30.
- Facebook: rotina "Facebook: postar versículos e engajar" é do @face.

Para ver e mexer nas rotinas: no agentes.chat, em Rotinas, ou pelo Maestro/Claude Code com as ferramentas do agentes.chat.

---

## 9. Acessos a pastas e pedidos de permissão

- Para ler outra pasta do computador, o agente pede ao dono do computador (`request_folder_access`). Ele decide no computador com o comando `agentes-runner folders allow "<caminho>" --agent <nome>`.
- Pastas liberadas para @maestro: `C:\Users\João\Downloads` e `D:\agentes\os-xilas\studio-1445b283\reencontro\jonas\p1`.

---

## 10. Como o Claude Code deve continuar

1. Ler este documento e a seção 7 (estado atual) antes de qualquer coisa.
2. Não postar nada no Facebook, YouTube ou Instagram sem aprovação do João e do revisor.
3. Não gastar verba (@ads) sem aprovação.
4. Conferir o Short e o reel do Jonas com o João antes de mexer neles.
5. Próximos passos sugeridos:
   - Decidir sobre o Short e o reel do Jonas (manter, privar ou apagar) e descobrir quem publicou.
   - Pedir ao @studio a folha v12 corrigida (cenas 5, 6, 7, 8, 10, 11 e verticais 1 e 2) e ao @revisor a aprovação.
   - Aprovar o documento de roteiros das 3 séries (artifact acima) e passar para @designer fazer a arte.
   - Confirmar o lembrete do Efésios 4:32 para 11/12.
   - Criar a planilha de concorrentes religiosos.
6. Pelo terminal, o Claude Code pode acessar as pastas da seção 2. Para qualquer ação no Facebook, YouTube ou Instagram, usar o navegador do agente dono do login (seção 3), ou pedir ao João para entrar de novo quando a sessão cair.

---

## 11. Lacunas que o João deve confirmar

- Quem publicou o Jonas parte 1 no YouTube e no Facebook (ninguém admitiu).
- Se @lodi e @tube têm pastas e logins próprios (não verificado neste documento).
- Se os vídeos longos do Filho Pródigo têm versões em mais de uma pasta (não verificado).
- Se a conta Google do canal também é a conta de acesso do João (não verificado).

Este documento foi escrito com o que o Maestro conseguiu ver em 10/12/2026. Atualizar sempre que o estado mudar.
