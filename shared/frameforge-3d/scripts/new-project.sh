#!/bin/bash
# Creates a fresh, writable FrameForge project from the template (the skill folder itself may be read-only).
#   bash new-project.sh <name> [--example <example-name>] [--dir <parent folder>]
# Default parent: ~/frameforge-projects. With --example, the example's script + storyboard are copied in and timing is estimated.
set -e
SKILL="$(cd "$(dirname "$0")/.." && pwd)"; NAME="${1:-}"; shift || true
[ -z "$NAME" ] && { echo "usage: new-project.sh <name> [--example <name>] [--dir <parent>]"; ls "$SKILL/examples" | sed 's/^/  example: /'; exit 1; }
EX=""; PARENT="${FRAMEFORGE_PROJECTS:-$HOME/frameforge-projects}"
while [ $# -gt 0 ]; do case "$1" in --example) EX="$2"; shift 2;; --dir) PARENT="$2"; shift 2;; *) shift;; esac; done
mkdir -p "$PARENT" 2>/dev/null || PARENT="$PWD"
DEST="$PARENT/$NAME"; [ -e "$DEST" ] && { echo "$DEST already exists. Pick another name."; exit 1; }
mkdir -p "$DEST"; (cd "$SKILL/template" && tar cf - --exclude=node_modules --exclude=out --exclude=.cache .) | (cd "$DEST" && tar xf -)
mkdir -p "$DEST/public/data"
if [ -n "$EX" ]; then
  [ -d "$SKILL/examples/$EX" ] || { echo "no example '$EX'. Available:"; ls "$SKILL/examples"; exit 1; }
  cp "$SKILL/examples/$EX/script.json" "$SKILL/examples/$EX/storyboard.json" "$DEST/public/"
else
  rm -f "$DEST/public/storyboard.json" "$DEST/public/script.json" "$DEST/public/data/"*.json 2>/dev/null || true
fi
echo "installing dependencies (Remotion, Three.js, React Three Fiber)..."
(cd "$DEST" && npm install --no-audit --no-fund --loglevel=error --prefer-offline)
if [ -n "$EX" ]; then (cd "$DEST" && python3 tools/audio/estimate.py public && npx tsx tools/validate.ts | tail -3); fi
echo; echo "project ready: $DEST"
echo "  cd $DEST"
echo "  npm run doctor      # proves this machine can render 3D"
echo "  npm run studio      # live preview (Remotion Studio)"
echo "  see $SKILL/SKILL.md for the full workflow"
