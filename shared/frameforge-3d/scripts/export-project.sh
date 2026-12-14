#!/bin/bash
# Zips a project (without node_modules/out) so it can be rendered at full quality on a computer with a GPU:
#   bash export-project.sh <project folder> → <project>.zip   (then on that computer: unzip, npm install, npm run render)
set -e
P="${1:?usage: export-project.sh <project folder>}"; N="$(basename "$(cd "$P" && pwd)")"
(cd "$P" && zip -qr "../$N.zip" . -x 'node_modules/*' 'out/*' '.cache/*' && echo "$(cd .. && pwd)/$N.zip")
echo "Render on the target computer:  unzip $N.zip -d $N && cd $N && npm install && npm run render   (the narration + mix .wav files in public/data are included)"
