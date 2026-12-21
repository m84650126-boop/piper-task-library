#!/bin/bash
source "$(dirname "$0")/env.sh"
"$P" agent/blind6.py freeze "$1"
for stage in initial "$1";do
 "$BL" -b "$A/results/$stage/scene.blend" -t 16 --python-exit-code 1 -P "$A/agent/render_locked.py" -- "$stage" > "logs/$stage.holdout" 2>&1 || { tail -15 "logs/$stage.holdout"; exit 1; }
done
"$P" agent/blind6.py pack
