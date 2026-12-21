#!/bin/bash
set -euo pipefail
source agent/env.sh
export ROUND_ID=$1
k=$2
D="$A/rounds/r$1/$k"
test ! -e "$D/locked"
mkdir -p "$D"
date -u +%FT%TZ >logs/$k-r$1.time
if [ "$1" -gt 1 ]; then
 cp "rounds/r$(($1-1))/$k/repair/"{start.blend,end.blend,spec.json} "results/$k/base/"
fi
bash agent/build.sh "$k" repair full
$P agent/usd9.py repair "$k"
if [ "$k" = "shelf" ];then
 sed "s/stage='release'/stage='repair'/" agent/pads.py >"$C/recheck_shelf.py"
else
 sed "s|results/blanket/release|results/blanket/repair|" agent/cloth.py >"$C/recheck_blanket.py"
fi
$I "$C/recheck_$k.py" >logs/$k-sim 2>&1 || { tail -20 logs/$k-sim;exit 1; }
cp -a results/$k/repair "$D/"
date -u +%FT%TZ >>logs/$k-r$1.time
echo "$k built"
