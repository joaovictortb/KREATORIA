@echo off
setlocal
set PYTHONIOENCODING=utf-8
set HF_HOME=D:\tts\hf
set UV_CACHE_DIR=D:\tts\uvcache
set TMP=D:\tts\tmp
set TEMP=D:\tts\tmp
set UV_TEMPDIR=D:\tts\tmp
if not exist D:\tts\tmp mkdir D:\tts\tmp
if not exist D:\tts\uvcache mkdir D:\tts\uvcache
cd /d D:\tts

echo === [0/5] limpar cache do C: ===
uv cache clean >nul 2>&1
if not exist D:\tts\venv\Scripts\python.exe (
  echo === [1/5] venv 3.12 ===
  uv venv D:\tts\venv --python 3.12 || goto :err
)

echo === [2/5] torch cu128 ===
uv pip install --python D:\tts\venv\Scripts\python.exe torch torchaudio --index-url https://download.pytorch.org/whl/cu128 || goto :err

echo === [3/5] chatterbox-tts + hf hub ===
uv pip install --python D:\tts\venv\Scripts\python.exe chatterbox-tts huggingface_hub || goto :err

echo === [4/5] checagem cuda ===
D:\tts\venv\Scripts\python.exe -c "import torch;print('torch',torch.__version__,'cuda',torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')" || goto :err

echo === [5/5] baixar pesos ===
D:\tts\venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('ResembleAI/chatterbox'); print('pesos ok')" || goto :err

echo INSTALL_OK
goto :eof
:err
echo INSTALL_FALHOU com codigo %errorlevel%
