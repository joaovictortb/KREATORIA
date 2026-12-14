#!/bin/bash
# FrameForge 3D: one-time setup. Safe to re-run.   bash scripts/setup.sh [--voice]
#   checks Node 18+ (22 recommended), npm, ffmpeg (optional), Python+numpy (optional, for sound effects),
#   warms the npm cache with Remotion + Three.js + React Three Fiber (so projects install fast),
#   and with --voice also builds a private Python env with the free local narrator (Kokoro) and Whisper (~0.9 GB).
set -u
say() { printf '%-14s %s\n' "$1" "$2"; }
ok=1
SKILL="$(cd "$(dirname "$0")/.." && pwd)"; FH="${FRAMEFORGE_HOME:-$HOME/.frameforge}"; mkdir -p "$FH"
NODE_V=$(node -v 2>/dev/null | sed 's/v//' | cut -d. -f1)
if [ -n "$NODE_V" ] && [ "$NODE_V" -ge 18 ]; then say node "ok ($(node -v))"; else say node "MISSING or too old: need Node.js 18+ (22 recommended): https://nodejs.org"; ok=0; fi
command -v npm >/dev/null && say npm "ok ($(npm -v))" || { say npm "MISSING (comes with Node.js)"; ok=0; }
command -v ffmpeg >/dev/null && say ffmpeg ok || say ffmpeg "not found (optional; needed for contact sheets and the sound mixer): apt install ffmpeg / brew install ffmpeg"
PYBIN=""; for p in python3.12 python3.11 python3.10 python3 python; do $p -c "import sys; assert sys.version_info >= (3, 9)" >/dev/null 2>&1 && PYBIN=$p && break; done
if [ -n "$PYBIN" ]; then if $PYBIN -c "import numpy, scipy" 2>/dev/null; then say python+numpy "ok"; else say python+numpy "installing numpy/scipy for the sound mixer"; $PYBIN -m pip install -q numpy scipy >/dev/null 2>&1 || $PYBIN -m pip install -q --break-system-packages numpy scipy >/dev/null 2>&1; $PYBIN -c "import numpy, scipy" 2>/dev/null && say python+numpy ok || say python+numpy "not available (optional). pip install numpy scipy"; fi; else say python "not found (optional: only for narration + sound mixer)"; fi
if [ $ok = 1 ]; then
  if [ ! -d "$FH/deps/node_modules/remotion" ]; then
    echo "warming the npm cache (Remotion, Three.js, React Three Fiber)..."
    mkdir -p "$FH/deps" && cp "$SKILL/template/package.json" "$FH/deps/package.json"
    (cd "$FH/deps" && npm install --no-audit --no-fund --loglevel=error >/dev/null 2>&1) || true
  fi
  [ -d "$FH/deps/node_modules/remotion" ] && [ -d "$FH/deps/node_modules/three" ] && say engine-deps "ok (remotion, three, @react-three/fiber cached)" || { say engine-deps "could not install. Check the internet connection / npm registry access, then re-run"; ok=0; }
fi
if [ "${1:-}" = "--voice" ]; then
  VENV="$FH/venv"
  if [ ! -x "$VENV/bin/python" ] && [ -n "$PYBIN" ]; then echo "building the Python env in $VENV (a few minutes)..."; $PYBIN -m venv "$VENV"; fi
  PY="$VENV/bin/python"
  if [ -x "$PY" ]; then
    "$PY" -c "import numpy, scipy, kokoro_onnx, faster_whisper" 2>/dev/null || { "$PY" -m pip install -q --upgrade pip >/dev/null 2>&1; "$PY" -m pip install -q numpy scipy kokoro-onnx faster-whisper >/dev/null 2>&1; }
    "$PY" -c "import numpy, scipy, kokoro_onnx, faster_whisper" 2>/dev/null && say voice-env "ok ($VENV)" || { say voice-env "BROKEN: run  $PY -m pip install numpy scipy kokoro-onnx faster-whisper"; ok=0; }
    "$PY" "$SKILL/template/tools/audio/voice.py" --download >/dev/null 2>&1 && say voice-model "ok (Kokoro)" || { say voice-model "download FAILED (needs github.com access; re-run)"; ok=0; }
    "$PY" -c "from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu', compute_type='int8')" >/dev/null 2>&1 && say whisper "ok (small.en)" || say whisper "download failed (word timing falls back to even spreading)"
  else say voice-env "needs Python 3.9+"; ok=0; fi
else say voice "skipped (run with --voice for the free local narrator; or bring your own recording)"; fi
chmod +x "$SKILL"/scripts/*.sh "$SKILL"/template/tools/audio/py 2>/dev/null
[ $ok = 1 ] && echo "All set. Next: bash $SKILL/scripts/new-project.sh my-video" || { echo "Fix the MISSING items above, then run setup.sh again."; exit 1; }
