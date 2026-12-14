# Estúdio Reencontro — contexto do projeto

Painel de produção de vídeos bíblicos curtos do ministério Reencontro em Família.
Projeto novo, criado do zero em 14/12/2026. Não substitui ainda o painel antigo (`maestro-7b25decf/painel-agentes`).

## Regras específicas
- Interface em português do Brasil com acentuação correta. Nomes de código em inglês.
- Nada pago. Tudo roda no PC local.
- Status de etapa é sempre derivado (`backend/app/dominio.py`), nunca gravado à mão.
- Nenhum número ou status "estimado": se não há medição, a UI mostra "Não medido".
- Motor de IA sem integração responde erro explícito ("não conectado"), nunca simula sucesso.
  Única exceção: modo demonstração, ligado à mão com `ESTUDIO_DEMO=1` (D-21).
- Escuta só em 127.0.0.1.

## Onde ler primeiro
- `docs/ARCHITECTURE.md` — estrutura e fluxo.
- `docs/PROJECT_STATUS.md` — o que existe, o que falta.
- `docs/DECISIONS.md` — por que as coisas são assim.
