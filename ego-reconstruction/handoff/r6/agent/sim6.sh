#!/bin/bash
source "$(dirname "$0")/env.sh"
"$P" agent/sim6.py
sed "s/stage=='detail'/stage in ('detail','surface','sim')/g" agent/blender6.py > "$C/sim_blender.py"
"$BL" -b --factory-startup -t 16 --python-exit-code 1 -P "$C/sim_blender.py" -- sim dev >logs/sim.blender 2>&1 || { tail -10 logs/sim.blender; exit 1; }
"$P" agent/dev6.py sim
"$P" agent/usd6.py sim
"$I" agent/verify6.py sim >logs/sim_test 2>&1
"$P" agent/cards6.py sim
tail -4 results/sim/tests.json
