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
Dados em `dados/estudio.db` (SQLite). Para copiar, feche o painel e copie a pasta `dados/` inteira.

**Vindo da 0.6.0 ou anterior:** na primeira abertura, `dados/estudio.json` é convertido e fica intacto como cópia.
Depois disso ele não é mais lido nem atualizado.

### Configuração (variáveis de ambiente, todas opcionais)
| Variável | Padrão | Para quê |
|---|---|---|
| `ESTUDIO_DADOS` | `dados/estudio.db` | arquivo de dados; áudios e imagens ficam ao lado, em `audio/` |
| `ESTUDIO_PIPELINE` | `../studio-1445b283/reencontro` | pasta que contém o pacote `estudio` (Flux) |
| `ESTUDIO_PYTHON_PIPELINE` | o Python do backend | Python do pipeline: Flux, LTX, narração e montagem (torch, diffusers, opencv, Pillow, requests) |
| `ESTUDIO_VOICE_STUDIO_URL` | `http://127.0.0.1:3900` | Voice Studio |
| `ESTUDIO_MUSICA` | `../shared/frameforge-projects/jose-egito/musica/Sad_Trio.mp3` | trilha de fundo da montagem |
| `ESTUDIO_MODELO_WHISPER` | `../shared/whisper/...` | modelo do faster-whisper |
| `ESTUDIO_SIMULTANEAS` | `2` | montagens, legendas e capas ao mesmo tempo (não usam a placa) |
| `ESTUDIO_TRAVA_GPU` | `D:/caches/gpu.lock` (se a pasta existir) | trava da placa; tem de ser o mesmo arquivo do pipeline |
| `ESTUDIO_DEMO` | desligado | `1` liga o modo demonstração |

### Modo demonstração (sem GPU)
Gera arquivos falsos para desenvolver a tela. Usa `dados-demo/` e mostra um aviso fixo no painel. No PowerShell:
```powershell
$env:ESTUDIO_DEMO="1"; $env:PYTHONPATH="."; python -m uvicorn app.main:app --host 127.0.0.1 --port 8769
```

## Frontend
```bash
cd frontend
npm install
npm run build        # gera dist/, que o backend serve em http://127.0.0.1:8769
npm run dev          # desenvolvimento em http://127.0.0.1:5173 (proxy para 8769)
```
