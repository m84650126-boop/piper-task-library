#!/bin/bash
source "$(dirname "$0")/env.sh"
sed -e "s@evaluation/freeze.json@evaluation/second/freeze.json@" -e "s@'left_2','right_2','left_1040','right_1040'@'left_8','right_8','left_1039','right_1039'@" -e "s@a=spec\['views'\]\[k\]@a=json.loads((A/'evaluation/second/cameras.json').read_text())[k]@" agent/render_locked.py > "$C/locked2.py"
"$P" agent/blind2.py freeze
for stage in detail surface;do
 "$BL" -b "$A/results/$stage/scene.blend" -t 16 --python-exit-code 1 -P "$C/locked2.py" -- "$stage" > "logs/$stage.test2" 2>&1 || { tail -14 "logs/$stage.test2"; exit 1; }
done
"$P" agent/blind2.py pack
