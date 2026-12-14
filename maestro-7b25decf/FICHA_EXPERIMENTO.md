# Ficha do experimento — Shorts Reencontro em Família

Regra: **cada vídeo testa UMA mudança**. Medir 48 h depois de postar (YouTube Studio → Análise).
Revisão junto com as métricas de sexta 18h. Veredito decide o padrão dos próximos vídeos.

## Métricas a anotar
- **Continuaram assistindo** (%): meta 75%.
- Duração média vista (s) e duração do vídeo (s).
- **Segundo em que a curva cai** (aba Análise → retenção). Corrigir o roteiro nesse ponto.
- Comentários (quantos repetem a palavra pedida).
- Views 48 h e origem (feed / busca / canal).

## Base de comparação (antes dos testes)
- YouTube semana 7-9/12: 12 Shorts, mediana 240 views. Séries em partes > versículo solto.
- Preencher: "Continuaram assistindo" de Rute p1, p2, p3 (sem gancho) → ___ / ___ / ___ %.

## Modelo
```
### Exp N — <nome>
Data:            Vídeo: <série parte, link>
Hipótese:        <mudança> sobe <métrica> de X para Y
Mudança única:   <o que mudou em relação ao vídeo base>
Resultado 48 h:  continuaram __% · duração média __ s · queda em __ s · comentários __ · views __
Veredito:        manter / descartar / repetir
Próximo teste:
```

## Registro

### Exp 1 — Gancho no 1º quadro + "Comenta AMÉM" (aprovado pelo João em 10/12)
Data: próximo vídeo do formato José.  Vídeo: ___
Hipótese: close de rosto + frase "E se…" visível no quadro 0 sobe "Continuaram assistindo" acima de 75%; "Comenta AMÉM" multiplica comentários.
Mudança única: abertura (gancho + cena 1 em close) e placa final. Voz, música, ritmo iguais.
Como produzir: `cenas_pN.json` → `"gancho": "..."` (≤50 caracteres, uma palavra em MAIÚSCULA). Ver `studio-1445b283/reencontro/estudio/README.md`.
Resultado 48 h: ___
Veredito: ___
Próximo teste sugerido: título do vídeo no padrão "E se…" (≤50 caracteres, sem hashtag no título).

## Fila de testes (um por vez)
0. **Sons de ambiente** (`"ambiente": true`, pronto em 10/12): entra DEPOIS do Exp 1 fechar. Hipótese: ambiente sobe a duração média vista. Prova: Rute p3 com ambiente (scratchpad da sessão). Lembrar crédito de `pN/creditos_sons.txt` na descrição.
1. Título "E se…" ≤50 caracteres, sem hashtag no título.
2. Horário fixo diário (ex.: 8h) vs. horário variável.
3. Duração ~60 s vs. ~90 s.
4. Capa com identidade fixa (mesma cor, 2 linhas, personagem).
