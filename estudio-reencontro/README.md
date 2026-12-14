# Estúdio Reencontro

Painel de produção de vídeos do Reencontro em Família. Ver `CLAUDE.md` e `docs/`.

## Requisitos
- Python 3.14 (ou 3.12+) e Node 22+.
- NVIDIA com `nvidia-smi` no PATH (opcional; sem ele a GPU aparece como "Não medido").

## Backend
```bash
cd backend
python -m pip install -r requirements.txt
PYTHONPATH=. python -m pytest -q          # testes
PYTHONPATH=. python -m uvicorn app.main:app --host 127.0.0.1 --port 8769
```
Dados em `dados/estudio.json` (ou `ESTUDIO_DADOS=<caminho>`).

## Frontend
```bash
cd frontend
npm install
npm run build        # gera dist/, que o backend serve em http://127.0.0.1:8769
npm run dev          # desenvolvimento em http://127.0.0.1:5173 (proxy para 8769)
```
