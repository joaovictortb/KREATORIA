#!/bin/bash
# Depois da fila 4-5: refaz as cenas fracas da parte 3 (v11) e remonta a parte 3 (a narração continua a mesma).
cd "$(dirname "$0")"
export HF_HOME='D:\caches\hf' HF_HUB_CACHE='D:\caches\hf\hub'
while ! grep -q "^FIM" p5_producao.log 2>/dev/null; do sleep 30; done
log=p3_refazer.log
python gen_cenas.py 3 v11 2,3,4,5,6,7 > "$log" 2>&1 && python - >> "$log" 2>&1 <<'PY'
import json
e = json.load(open("p3/escolha.json"))
for n in (2, 3, 4, 5, 6, 7):
    e[f"{n:02d}"] = 11
json.dump(e, open("p3/escolha.json", "w"), indent=1)
PY
python build_p.py 3 >> "$log" 2>&1
echo "FIM $?" >> "$log"
