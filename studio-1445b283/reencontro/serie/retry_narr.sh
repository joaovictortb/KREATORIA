#!/bin/bash
cd "C:/Users/João/agentes/os-xilas/studio-1445b283/reencontro/serie"
for i in $(seq 1 12); do
  python -I narr_serie.py "C:/Users/João/agentes/os-xilas/studio-1445b283/reencontro/moises-mar-vermelho" >> narr_moises.log 2>&1 && [ $(ls ../moises-mar-vermelho/voz 2>/dev/null | wc -l) -ge 6 ] && echo ALLDONE >> narr_moises.log && exit 0
  echo "retry $i" >> narr_moises.log; sleep 300
done
