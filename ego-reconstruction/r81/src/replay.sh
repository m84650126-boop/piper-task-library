#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
source env.sh
root=$PWD
[[ -f input/large.pt && ! -e replay.started ]] || { echo 'Require a staged clean run and input/large.pt';exit 1; }
touch replay.started
if [[ "${1:-all}" != new ]];then
 (cd r6;export C="$PWD/cache";for p in decode extra6 anchors axes bottles;do python3 agent/$p.py;done)
 (cd r8;export C="$PWD/cache";python3 agent/decode.py)
 bash src/history.sh r6
 bash src/history.sh r8
fi
if [[ "${1:-all}" == history ]];then exit 0;fi
for k in cup sponge;do
 cd "$root/$k"
 export C="$PWD/cache"
 python3 ../r8/agent/decode.py
 python3 ../src/survey.py "$k"
 if [[ "$k" == cup ]];then python3 ../src/stereo81.py cup 14 81 162;else python3 ../src/stereo81.py sponge 0 314 577;fi
 python3 ../src/fuse81.py "$k"
 PYTHONPATH="$PYTHONPATH:$root/torch-lib" python3 ../src/segment81.py "$k"
done
cd "$root"
bash src/run_new.sh v0 build
for k in cup sponge;do
 cd "$root/$k"
 mkdir initial
 cp world.json initial/
 (cd initial;PYTHONPATH="$root/sim" "$SIM_PY" -B ../../src/physics81.py >solver.log 2>&1)
 python3 ../src/feedback.py replay
 python3 ../src/contact_repair.py
 python3 ../src/second_pass.py
 python3 ../src/seal.py
 "$BLENDER" -b --factory-startup -t 12 --python-exit-code 14 -P ../src/playback.py
done
cd "$root"
python3 src/blind_packet.py
touch replay.complete
