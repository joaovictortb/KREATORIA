# Estúdio Reencontro: fluxo de produção

Código único para produzir as séries bíblicas. Cada série é só configuração.

## Rodar

```bash
cd D:/agentes/os-xilas/studio-1445b283/reencontro
python -m estudio produzir moises 1            # vertical e horizontal
python -m estudio produzir moises 0 --formatos v
python -m estudio aprovar moises 1             # depois de ver pN/revisao_imagens_v.jpg
python -m unittest estudio.test_estudio        # testes sem GPU
```

Rodar de novo continua de onde parou. Cena com prompt alterado é refeita sozinha (registro por hash).

## Etapas

| Etapa | Módulo | Placa | Filtro de qualidade |
|---|---|---|---|
| imagens | `imagens.py` (SDXL) | trava | aviso se o prompt passa de 77 tokens |
| revisão | `qualidade.folha_revisao` | não | **pausa** até `pN/imagens_aprovadas.txt` |
| animação | `animacao.py` (LTX 2B) | trava | só cenas com `"anima"` |
| narração | `narracao.py` (Voice Studio) | trava, sem descarregar a voz | Whisper: refaz abaixo de 90%, **falha** abaixo de 80% |
| montagem | `montagem.py` (ffmpeg) | não | linha do tempo em quadros inteiros |
| conferência | `qualidade.conferir_video` | não | **falha** com resolução errada, sem áudio, fora de -14 LUFS ±1,5, tela preta |

Estado de cada etapa em `pN/estado.json`. Log completo em `pN/producao.log`.

## Regras de memória (placa de 8 GB)

- `gpu.trava_gpu` é uma trava entre processos (`D:/caches/gpu.lock`). Só um processo do estúdio usa a placa por vez. Quem está usando fica em `D:/caches/gpu.lock.json`.
- Ao pegar a trava, o fluxo descarrega os modelos do Voice Studio e espera memória livre: 6 GB de placa e 6 GB de RAM para imagens e animação, 3 GB e 4 GB para narração.
- Cada etapa roda em processo próprio. Quando o processo termina, toda a memória é devolvida.
- Nunca rodar SDXL ou LTX fora do fluxo enquanto ele estiver produzindo. Foi isso que derrubou o Voice Studio em 10/12.

## Série

`reencontro/<serie>/`:

- `serie.json`: slug, titulo, livro, abrev, total de partes, voz (arquivo em `vozes/`), musica, credito_musica.
- `roteiro/parteN.md`: tabela `| nº | frase | ref | desc | pers |`. A parte 0 é o protótipo.
- `cenas_pN.json`: por cena, `prompt` (rico, em inglês: ação exata da frase, enquadramento, cenário e luz), `ip` (0 = sem rosto de referência), `neg` e `seed` (opcionais) e `anima` (prompt de movimento para o LTX).

## Padrão de qualidade (pedido do João, 10/12/2026)

- Cada imagem mostra exatamente o que o narrador diz naquele momento. Cenas seguidas nunca têm o mesmo enquadramento.
- Sem IP-Adapter de rosto por padrão: ele deixava todas as cenas como retrato do mesmo homem.
- Animação nas cenas de ação, como os camelos de José, parte 1.
- Narração de senhor idoso, calma e pausada, com 0,6 s de respiro entre frases.
- Música ambiente baixa, que abaixa quando o narrador fala. Volume final em -14 LUFS.
- Créditos na descrição: voz (MLS, CC BY 4.0, quando for clone) e música (Kevin MacLeod, CC BY 4.0).

## Gancho e pedido de comentário (formato José, 10/12 noite)

Base: método do canal de Shorts com IA do Matheus Celtic (rosto em close no 1º quadro; "Comenta PALAVRA" no fim).

- `cenas_pN.json` → `"gancho": "E se Deus te pedisse para ir embora AGORA?"`: frase grande já visível no **quadro 0** (sem fade do preto), por 3,6 s (`GANCHO_SEG`). A palavra toda em MAIÚSCULA sai em dourado. Fonte **Cinzel** peso 800 (`estudio/fontes/Cinzel-var.ttf`, licença OFL 1.1 em `OFL-Cinzel.txt`; escolhida pelo João entre 18 amostras). Até 50 caracteres; começar com "E se…".
- A **cena 1 deve ser um close de rosto reagindo** (emoção forte). A primeira frase da narração deve sustentar o gancho.
- `"comenta": "AMÉM"` (padrão): placa final mostra "Comenta AMÉM". `""` desliga.
- Nunca pedir "se inscreve" no meio do vídeo.
- Cada mudança é um experimento: registrar em `maestro-7b25decf/FICHA_EXPERIMENTO.md`.

## Sons de ambiente (10/12 noite, S1) — `estudio/sons.py`
- Liga com `"ambiente": true` no serie.json (formato José). Sem isso, nada muda.
- Biblioteca `reencontro/sons/<tag>.wav` (loop sem emenda, volume próprio por tipo em `sons.ALVO`). Montar de novo: `python -m estudio.sons construir`; ouvir: `python -m estudio.sons ouvir mar`.
  - Sintetizados aqui (sem licença): vento, mar, lamparina, noite (vento noturno abafado, sem grilo), casa.
  - Wikimedia Commons (brutos em `D:/caches/sons_brutos`): campo (brisa+pássaros), ovelhas, cabras, chuva, vento_forte (domínio público/CC0) e **fogo (CC BY 4.0: crédito obrigatório)**.
- Escolha por cena: `"som": "noite+fogo"` no cenas_pN.json (`""` = sem som) ou automático pelas palavras do prompt (base = lugar, detalhe = bicho/fogo/lamparina).
- Mixagem: ambiente abaixa sozinho quando o narrador fala (sidechain). Ajuste geral: `render_jose.AMBIENTE_DB`.
- Créditos usados vão para `pN/creditos_sons.txt` → copiar na descrição do post.

## Mesmo rosto: LoRA por personagem (10/12 noite, P1) — `estudio/personagem.py`
- serie.json: `"personagens": {"rute": {"gatilho": "rtxrute", "classe": "young woman", "ficha": "..."}}`.
- Fluxo: `retrato` (6 rostos) → `retrato --escolha N` (rosto oficial) → `dataset` (24 variações com IP-Adapter) → `treinar` (LoRA rank 16, 704x1024, ~1200 passos) → `teste` (6 cenas). Folhas .jpg em `<serie>/personagens/<nome>/` para revisão.
- Nas cenas: `"personagens": ["rute"]` (e opcional `"peso_lora": 0.9`). `imagens.py` carrega o LoRA e põe o gatilho no prompt. Cena sem isso: igual a antes (hash não muda).
- IP-Adapter só no dataset; nas cenas, LoRA (não prende o enquadramento).

## Elenco de vozes da novela (10/12 noite, T5) — `estudio/elenco.py`
- 20 locutores do MLS português (test+dev, CC BY 4.0) em `vozes/elenco/refs/` com fichas (tom, limpeza) em `vozes/elenco/fichas.json`.
- `amostras` gera a mesma frase em todas → `vozes/elenco/elenco_amostras.mp3` + `LEIA.txt` (ordem). João escolhe no ouvido.
- `papel mulher_jovem mls_XXXX` grava `vozes/voz_elenco_mulher_jovem.json` (usar como `voz` normal).
- Regras: Jesus e Deus falam pela voz do narrador ("E Jesus disse…"). Criança: o MLS não tem; fica de fora por enquanto.

## Lições (10/12)
- Imagens: txt2img e img2img (esboço) em passadas separadas, cada uma com `from_single_file`; nunca `from_pipe` + segundo `enable_model_cpu_offload` (trava 8 GB).
- Orquestrador força stdout UTF-8 (barras de progresso quebravam em cp1252).
- Cartão final: fonte Georgia copiada para TMP e fundo 0x32230f (acima do limiar do blackdetect).
- Roteiro: só cenas que o modelo faz bem; milagres/multidões fora de quadro. `anima` só em caminhar, vento, close.

### Chiado nas emendas da narração (10/12, noite)
- Causa: `vozes/ref_charon_jose09.wav` terminava com 120 ms de outra palavra cortada. O VoxCPM2 "continua" a referência e cada bloco nascia com ~60-500 ms de estática (planicidade espectral >0,2) antes da 1ª palavra.
- Correção: `voz_G_charon.json` usa `ref_charon_jose09_limpo.wav` (cortada no silêncio em 11,10 s, fade 0,12 s). A original fica intacta.
- Guarda: `narracao.estatica_nas_pontas()` descarta a tentativa com chiado no começo ou fim; `PONTAS` aplica fade 15 ms in / 40 ms out em cada fala.
- Regra: toda referência de clone deve começar e terminar em silêncio e conter só o texto do `.txt`.

### Formato 1min30 (10/12, em teste: Filho Pródigo)
- `serie.json` opcional:
  - `"ritmo": {"velocidade": 0.9, "pausa_frase": 0.45, "pausa_virgula": 0.15, "gap": 1.0}`
    - velocidade: speed do Voice Studio (atempo, mantém o tom)
    - pausas: `narracao.respirar()` insere silêncio no respiro depois de ponto/vírgula (corte no ponto de menor energia) e desloca os tempos das palavras
    - gap: respiro entre blocos no `render_jose`
  - `"nitidez": true` → etapa `nitidez` (depois da revisão): `imagens.refinar()` sobe 1,3x e faz img2img força 0,3 nas escolhidas (~25-60 s/imagem). Original em `cenaXX_f_base.png`.
- Ritmo medido: Rute p3 = 3,0 palavras/s (rápido). Alvo ≈ 2,2.
- Roteiro: frases ≤ 12 palavras, uma ideia por frase, palavras do dia a dia, gancho na 1ª frase, lição no fim; ~165 palavras e ~16 cenas para 1min30.
