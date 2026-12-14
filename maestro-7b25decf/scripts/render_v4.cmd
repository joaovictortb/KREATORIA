@echo off
setlocal
set VIDEO=C:\Users\João\agentes\os-xilas\shared\video
set SCR=C:\Users\João\agentes\os-xilas\shared\imagens\scripts
set PY=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe
set DEST=C:\Users\João\agentes\os-xilas\maestro-7b25decf\reels

for %%S in (reel-rute-v4 reel-efesios-v4) do (
  echo ===== RENDER %%S =====
  cd /d "%VIDEO%\%%S"
  call npx --yes hyperframes@0.10.10 render
  if errorlevel 1 ( echo RENDER_FAIL %%S & exit /b 1 )
)

echo ===== MIX PAD =====
for %%S in (reel-rute-v4 reel-efesios-v4) do (
  call :latest %%S
)

echo ALL_OK
exit /b 0

:latest
set SLUG=%1
for /f "delims=" %%F in ('dir /b /o-d "%VIDEO%\%SLUG%\renders\*.mp4"') do (
  set NEWEST=%%F
  goto :got
)
:got
echo %%SLUG %%NEWEST
"%PY%" -u "%SCR%\..\..\..\maestro-7b25decf\scripts\mix_pad_ambiente.py" "%VIDEO%\%SLUG%\renders\%NEWEST%" "%DEST%\%%SLUG%%-pad.mp4"
exit /b 0
