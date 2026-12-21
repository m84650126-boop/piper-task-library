set -eu
source agent/env.sh
k=$1
stage=${2:-trial}
date -u +%FT%TZ >logs/$k-$stage.time
$P agent/$k.py "$stage"
$BL -b --factory-startup -t 18 --python-exit-code 1 -P "$A/agent/render.py" -- "$k" "$stage" "${3:-quick}" >logs/$k-$stage-out 2>&1 || { tail -20 logs/$k-$stage-out;exit 1; }
$P agent/measure.py "$k" "$stage"
date -u +%FT%TZ >>logs/$k-$stage.time
