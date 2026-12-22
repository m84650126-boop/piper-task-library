#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source env.sh
export ASSETS="$PWD" BL="${BLENDER:-/opt/blender/blender}"
ROOT="$PWD"
export PYTHONPATH="$PYTHONPATH:$PWD/torch-lib"
function sim { PYTHONPATH="$ROOT/sim" "${SIM_PY:-/opt/conda/bin/python}" -B "$@"; }
function begin { cd "$ROOT/$1";export A="$PWD" C="$PWD/cache"; }
function blend { "$BL" -b --factory-startup -t 12 --python-exit-code 13 -P "$ROOT/src/historical_blender.py" -- "$@"; }
case "$1" in
 r6)
  begin r6
  python3 agent/segment.py
  python3 agent/fit6.py
  python3 agent/compose6.py detail
  python3 agent/fuse6.py detail
  python3 agent/reserve2.py
  python3 agent/surface6.py
  python3 agent/sim6.py
  sed "s/stage=='detail'/stage in ('detail','surface','sim')/g" agent/blender6.py >agent/sim_blender.py
  blend sim_blender sim dev
  sim agent/usd6.py sim
  sim agent/verify6.py sim
  python3 agent/cards6.py sim
  blend rerender r6
  PYTHONPATH="$PYTHONPATH:$PWD/agent" python3 "$ROOT/src/extra_views.py"
  blend rerender r6 evaluation/release/cameras.json
  ;;
 r8)
  begin r8
  python3 agent/masks.py
  python3 agent/fit.py
  python3 agent/packing.py
  for stage in trial release;do
   python3 agent/build.py "$stage"
   python3 agent/texture.py "$stage"
   for key in books toys;do
    blend blender8 "$key" "$stage" full
    sim agent/usd8.py "$stage" "$key"
   done
   sim agent/verify.py "$stage"
   if [ "$stage" = trial ];then python3 agent/settle.py;fi
  done
  blend rerender r8
  ;;
 *) exit 1;;
esac
touch "$ROOT/$1.done"
