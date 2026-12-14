#!/bin/sh
# For containers/VMs with no GPU where Chrome cannot create a WebGL context: runs Chrome with in-process software GL.
#   FF_REAL_CHROME=/path/to/chrome FF_CHROME=<this file> FF_GL=swiftshader npm run doctor
REAL="${FF_REAL_CHROME:-/usr/bin/chromium}"
[ -n "${FF_CHROME_LIBS:-}" ] && export LD_LIBRARY_PATH="$FF_CHROME_LIBS:${LD_LIBRARY_PATH:-}"
exec "$REAL" "$@" --in-process-gpu --enable-unsafe-swiftshader --use-gl=angle --use-angle=swiftshader
