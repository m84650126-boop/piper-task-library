#!/bin/bash
source "$(dirname "$0")/env.sh"
sed -e "s@evaluation/freeze.json@evaluation/release/freeze.json@" -e "s@'left_2','right_2','left_1040','right_1040'@'left_5','right_5','left_1037','right_1037'@" -e "s@a=spec\['views'\]\[k\]@a=json.loads((A/'evaluation/release/cameras.json').read_text())[k]@" agent/render_locked.py > "$C/release_blender.py"
"$BL" -b "$A/results/sim/scene.blend" -t 16 --python-exit-code 1 -P "$C/release_blender.py" -- sim >logs/release.blender 2>&1 || { tail -14 logs/release.blender;exit 1; }
"$P" agent/release6.py pack
