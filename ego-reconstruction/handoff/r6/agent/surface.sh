#!/bin/bash
source "$(dirname "$0")/env.sh"
"$P" agent/surface6.py
sed "s/stage=='detail'/stage in ('detail','surface')/g" agent/blender6.py > "$C/surface_blender.py"
"$BL" -b --factory-startup -t 16 --python-exit-code 1 -P "$C/surface_blender.py" -- surface dev >logs/surface.blender 2>&1 || { tail -10 logs/surface.blender; exit 1; }
"$P" agent/dev6.py surface
"$P" agent/usd6.py surface
