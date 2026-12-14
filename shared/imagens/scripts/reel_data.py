# -*- coding: utf-8 -*-
"""Roteiros dos Reels da semana 1 (task #14) - narracao + texto na tela + cena."""
import visual_kit as vk

CREAM = (247, 238, 225)
GOLD_L = (232, 195, 154)
E = vk.ESPRESSO
# Narracao (regra do Joao Victor, 2026-12-03, ATUALIZADA): voz masculina GRAVE, tipo narracao de Biblia.
# Vale para todo Reel novo. Aposentado o edge-tts com pitch forcado (pt-BR-AntonioNeural -18Hz +25%):
# era a causa do som robotico (retorno do Joao: "horrivel, quero qualidade"). NAO usar mais em Reel novo.
# Novo padrao: Gemini TTS (gemini-2.5-flash-preview-tts), voz 'Charon' (grave e natural, ~94-107 Hz),
# sem pitch artificial. Renderer obrigatorio: gerar_reels_voz_natural.py (synth + atempo=1.15).
VOZ_PADRAO = dict(engine='gemini', voice='Charon', model='gemini-2.5-flash-preview-tts', atempo='1.15')

SKY_DAWN = [(0.00,(58,30,24)),(0.26,(112,54,40)),(0.48,(178,96,64)),(0.63,(226,166,120)),(1.00,(240,196,152))]
SKY_SOFT = [(0.00,(74,40,31)),(0.30,(140,68,50)),(0.52,(196,118,78)),(0.62,(232,179,133)),(1.00,(232,179,133))]
SKY_DARK = [(0.00,(26,19,16)),(0.32,(56,38,30)),(0.55,(104,64,48)),(0.68,(150,100,74)),(1.00,(180,130,98))]
SKY_LIGHT = [(0.00,(120,66,48)),(0.28,(178,104,72)),(0.50,(226,164,120)),(0.66,(244,206,166)),(1.00,(250,224,188))]

REELS = {
 'ter': {
  'name': '2026-12-08_historia-biblica_rute_reel-1080x1920',
  # voz: herda VOZ_PADRAO (voz grave)
  'blocks': [
   dict(plan=4.0,
        narr='Ela podia ter voltado pra casa. Escolheu ficar.',
        scene=dict(sky=SKY_DAWN, horizon=0.66, sun=(0.5,0.63), sun_r=0.075, road=(0.5,0.05,0.62,0.52), seed=11),
        text=[('big','Podia ter voltado.',86,CREAM,3),('big','Escolheu ficar.',86,CREAM,3)]),
   dict(plan=6.0,
        narr='Noemi voltava pra sua terra, sem marido e sem os filhos. A nora, Rute, nao aceitou se despedir.',
        narr_fix='Noemi voltava pra sua terra, sem marido e sem os filhos. A nora, Rute, não aceitou se despedir.',
        scene=dict(sky=SKY_SOFT, horizon=0.60, sun=(0.74,0.57), sun_r=0.065, road=(0.28,0.02,0.22,0.06), hills=(0.03,0.02,0.01), seed=12),
        text=[('big','Rute não aceitou',78,E if False else CREAM,2),('big','se despedir',78,CREAM,2),('small','Noemi voltava sem o marido e sem os filhos.',28,GOLD_L,3)]),
   dict(plan=8.0,
        narr='Aonde quer que tu fores, irei eu. O teu povo e o meu povo, o teu Deus e o meu Deus.',
        narr_fix='Aonde quer que tu fores, irei eu… o teu povo é o meu povo, o teu Deus é o meu Deus.',
        scene=dict(sky=SKY_DAWN, horizon=0.70, sun=(0.5,0.62), sun_r=0.115, road=(0.5,0.06,0.72,0.5), seed=13),
        text=[('kicker','Rute 1:16 · ARC',25,GOLD_L,1),('big','O teu povo é o meu povo, o teu Deus é o meu Deus.',58,CREAM,5)]),
   dict(plan=8.0,
        narr='Rute nao ficou pelo que tinha. Ficou por amor. E Deus honrou essa fidelidade.',
        narr_fix='Rute não ficou pelo que tinha. Ficou por amor. E Deus honrou essa fidelidade.',
        scene=dict(sky=SKY_LIGHT, horizon=0.62, sun=(0.5,0.55), sun_r=0.10, seed=14),
        text=[('big','Ficou por amor.',88,CREAM,2),('small','E Deus honrou essa fidelidade.',28,GOLD_L,3)]),
   dict(plan=4.0,
        narr='Marque alguem que e familia pra voce. De sangue ou de coracao.',
        narr_fix='Marque alguém que é família pra você — de sangue ou de coração.',
        scene=dict(sky=SKY_LIGHT, horizon=0.68, sun=(0.5,0.40), sun_r=0.10, seed=15, vignette=0.42),
        text=[('big','Marque quem é família pra você.',68,CREAM,4),('small','de sangue ou de coração · comente “amém”',26,GOLD_L,3)]),
  ],
 },
 'sex': {
  'name': '2026-12-11_versiculo_perdao-efesios-4-32_reel-1080x1920',
  # voz: herda VOZ_PADRAO (voz grave)
  'blocks': [
   dict(plan=3.0,
        narr='Perdao nao e sentimento. E decisao.',
        narr_fix='Perdão não é sentimento. É decisão.',
        scene=dict(sky=SKY_DARK, horizon=0.58, sun=(0.5,0.55), sun_r=0.055, sun_amt=0.70, rays=False, seed=21, scrim_top=0.42),
        text=[('big','Perdão é decisão.',88,CREAM,3)]),
   dict(plan=7.0,
        narr='Machucar e humano. Guardar a magoa e escolha. E escolha se desfaz.',
        narr_fix='Machucar é humano. Guardar a mágoa é escolha. E escolha se desfaz.',
        scene=dict(sky=SKY_DARK, horizon=0.63, sun=(0.5,0.60), sun_r=0.05, sun_amt=0.55, rays=False, seed=22, scrim_top=0.44),
        text=[('big','Guardar mágoa',78,CREAM,2),('big','é escolha.',78,CREAM,2),('small','e escolha se desfaz',28,GOLD_L,2)]),
   dict(plan=8.0,
        narr='Antes, sede uns para com os outros benignos, misericordiosos, perdoando-vos uns aos outros, como tambem Deus vos perdoou em Cristo.',
        narr_fix='Antes, sede uns para com os outros benignos, misericordiosos, perdoando-vos uns aos outros, como também Deus vos perdoou em Cristo.',
        scene=dict(sky=SKY_SOFT, horizon=0.66, sun=(0.5,0.55), sun_r=0.095, sun_amt=1.0, seed=23),
        text=[('kicker','Efésios 4:32 · ARC',25,GOLD_L,1),('big','Como também Deus vos perdoou em Cristo.',58,CREAM,4)]),
   dict(plan=6.0,
        narr='Se Deus perdoou voce, comece por perdoar quem esta perto.',
        narr_fix='Se Deus perdoou você, comece por perdoar quem está perto.',
        scene=dict(sky=SKY_LIGHT, horizon=0.70, sun=(0.5,0.60), sun_r=0.10, seed=24),
        text=[('big','Comece por quem',74,CREAM,2),('big','está perto.',74,CREAM,2)]),
   dict(plan=4.0,
        narr='Salve pra lembrar disso quando a magoa bater.',
        narr_fix='Salve pra lembrar disso quando a mágoa bater.',
        scene=dict(sky=SKY_LIGHT, horizon=0.72, sun=(0.5,0.35), sun_r=0.11, seed=25, vignette=0.40),
        text=[('big','Salve pra lembrar',70,CREAM,3),('big','quando a mágoa bater.',70,CREAM,3)]),
  ],
 },
}
