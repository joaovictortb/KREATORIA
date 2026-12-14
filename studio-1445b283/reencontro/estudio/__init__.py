"""Estúdio Reencontro: fluxo de produção de vídeos (roteiro -> imagens -> animação -> narração -> montagem -> conferência).

Regras do fluxo:
- Uma tarefa de GPU por vez (gpu.trava_gpu): placa de 8 GB não comporta SDXL/LTX e o Voice Studio juntos.
- Cada etapa roda em processo próprio (etapas.rodar): toda a memória volta ao sistema quando a etapa termina.
- Etapas são retomáveis: o que já existe e não mudou é pulado (estado.json por parte).
- Filtros de qualidade entre as etapas (qualidade.py): nada segue para a próxima etapa se falhar.
"""
