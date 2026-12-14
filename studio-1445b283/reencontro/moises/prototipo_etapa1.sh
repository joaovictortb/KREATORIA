#!/bin/bash
# Protótipo Moisés, etapa 1: espera a parte 4 do Jonas, pausa a fila do Jonas (parte 5) e gera as imagens pelo fluxo novo.
# Para na revisão das imagens (o Claude confere a folha antes de animar).
cd "$(dirname "$0")/.."
while ! grep -q "^FIM" jonas/p4_producao.log 2>/dev/null; do sleep 20; done
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { \$_.ProcessId -ne \$PID -and \$_.CommandLine -match 'fila_p4_p5|gen_cenas.py 5|narr_vox.py 5|build_p.py 5' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force -ErrorAction SilentlyContinue }"
python -m estudio produzir moises 0 --formatos v
