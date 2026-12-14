#!/bin/bash
# Fila: espera a parte 3 terminar e produz as partes 4 e 5 (imagens -> narração voz A -> montagem).
cd "$(dirname "$0")"
export HF_HOME='D:\caches\hf' HF_HUB_CACHE='D:\caches\hf\hub'
while ! grep -q "^FIM" p3_narr_build.log 2>/dev/null; do sleep 20; done
for n in 4 5; do
  log="p${n}_producao.log"
  echo "== imagens" > "$log"
  python gen_cenas.py $n v10 >> "$log" 2>&1 || { echo "FIM erro imagens" >> "$log"; continue; }
  echo "== narração" >> "$log"
  python narr_vox.py $n >> "$log" 2>&1 || { echo "FIM erro narração" >> "$log"; continue; }
  echo "== montagem" >> "$log"
  python build_p.py $n >> "$log" 2>&1
  echo "FIM $?" >> "$log"
done
