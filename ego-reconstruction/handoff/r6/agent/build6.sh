#!/bin/bash
source "$(dirname "$0")/env.sh"
"$P" agent/compose6.py "$1"
if [ "$1" != initial ];then "$P" agent/fuse6.py "$1";fi
"$BL" -b --factory-startup -t 14 --python-exit-code 1 -P "$A/agent/blender6.py" -- "$1" dev >"logs/$1.blender" 2>&1
"$P" agent/dev6.py "$1"
