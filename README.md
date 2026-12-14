# KREATORIA

Monorepo do pipeline Reencontro em Família.

## Pastas
- `estudio-reencontro/` — painel (backend FastAPI + frontend Vite). Comece aqui.
- `studio-1445b283/` — estúdio / pipeline de produção (scripts).
- `shared/` — libs e utilitários compartilhados (sem pesos/vendor).
- `maestro-7b25decf/` — orquestração, docs e scripts de postagem.

Mídia (mp4, wav, png, modelos) **não** vai pro Git — gera local.

## Rodar o painel
```bash
cd estudio-reencontro/backend
python -m pip install -r requirements.txt
set PYTHONPATH=.
python -m uvicorn app.main:app --host 127.0.0.1 --port 8769

cd ../frontend
npm install
npm run build
```
Abrir http://127.0.0.1:8769
