# Cérebro Vídeo IA — Reencontro em Família

Base de conhecimento do agente especialista em vídeo com IA. Criado em 10/12/2026.
Ler este arquivo primeiro. Pesquisa anterior (imagem, voz, formato): `studio-1445b283/reencontro/estudio/PESQUISA_QUALIDADE.md`.

## Tipos de vídeo (decisão João 10/12)
- **TIPO A** = formato atual em produção (imagens SDXL + narração + parallax/LTX). Continua, não mexer.
- **TIPO B** = novela: cenas animadas + personagens com voz própria e boca sincronizada. Protótipo; só publica com OK do João.
- Tudo neste cérebro é sobre o TIPO B.

## Regra de ouro do João
1. Local e gratuito primeiro (RTX 5060 Ti 8 GB, 32 GB RAM, i7-9700F).
2. API paga só por último, barata, e só com OK do João.
3. Não mexer no que já funciona. Cada mudança = 1 experimento (`maestro-7b25decf/FICHA_EXPERIMENTO.md`).
4. Regras religiosas valem sempre (ARC, sem rosto de Jesus, época correta, mesma persona).

## Árvore de pensamento

```
Qualidade do vídeo
├── IMAGEM (já bom: SDXL Juggernaut, refino 1,5x)
│   └── Consistência de personagem → 03_PERSONAGENS
├── MOVIMENTO (hoje: LTX 0.9.8 2B em cenas de ação)
│   ├── Wan 2.2 TI2V-5B  ← melhor qualidade que cabe em 8 GB
│   ├── LTX-2.3 GGUF Q4  ← gera áudio junto; 8 GB não confirmado
│   └── Wan2GP = uma interface só p/ todos, feita p/ pouca VRAM → 01_MOTORES
├── PERSONAGEM FALANDO (novela)
│   ├── Voz própria por personagem (VoxCPM2 + referência diferente) → 02_NOVELA
│   └── Boca sincronizada: InfiniteTalk / MultiTalk (480p) ou LTX-2.3 áudio→vídeo
├── SOM (efeitos: mar, vento, multidão) → 02_NOVELA
├── ROTEIRO (o que mais pesa) → 04_ROTEIRO
├── CRESCIMENTO + POLÍTICA YouTube → 05_CRESCIMENTO
└── APIs pagas (último recurso) → 06_APIS
Plano de testes em ordem → 07_PLANO_TESTES
```

## Conclusão em 5 linhas
1. **Roteiro e gancho valem mais que modelo.** Dados nossos: história em série 200–500 views, reflexão solta 2–11.
2. **Animar tudo localmente é possível**, mas lento (~10 min por 5 s com Wan 2.2 em 8 GB). Rodar de madrugada.
3. **Novela com voz própria é o salto de qualidade**: narrador + 2–3 falas de personagem com boca sincronizada por episódio. Resto continua narrado.
4. **Política do YouTube (jul/2026)** pune vídeo repetitivo de template, não IA. Nosso diferencial (roteiro original, revisor, série) protege o canal.
5. **API só para o gancho** (4 s por episódio ≈ US$ 0,20) se o local não bastar.

## Arquivos
| Arquivo | Conteúdo |
|---|---|
| 01_MOTORES_VIDEO_LOCAL.md | modelos de vídeo que cabem na máquina |
| 02_NOVELA_VOZ_SOM.md | vozes por personagem, lip-sync, efeitos sonoros |
| 03_PERSONAGENS.md | mesmo rosto em todas as cenas |
| 04_ROTEIRO.md | estrutura de episódio, gancho, falas |
| 05_CRESCIMENTO.md | o que o mercado fala, política YouTube |
| 06_APIS.md | preços se um dia pagar |
| 07_PLANO_TESTES.md | ordem dos experimentos e status |
