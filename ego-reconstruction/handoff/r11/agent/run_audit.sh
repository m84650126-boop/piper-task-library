#!/bin/bash
set -euo pipefail
source agent/env.sh
export ROUND_ID=$1
k=$2
D="$A/rounds/r$1/$k"
test -e "$D/repair/tests.json"
date -u +%FT%TZ >logs/$k-audit$1.time
$P agent/compare.py seal "$k"
$BL -b --factory-startup -t 18 --python-exit-code 1 -P "$A/agent/compare.py" -- "$k" >logs/$k-audit 2>&1 || { tail -20 logs/$k-audit;exit 1; }
$P agent/compare.py collect "$k"
$P agent/regression.py "$k" "regression$1"
date -u +%FT%TZ >>logs/$k-audit$1.time
$P - "$k" "$1" <<'PY'
from pathlib import Path
import sys,zipfile
k,n=sys.argv[1:];d=Path('rounds')/('r'+n)/k
with zipfile.ZipFile(k+'_assets'+n+'.zip','w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for p in [*d.rglob('*'),Path(f'logs/{k}-r{n}.time'),Path(f'logs/{k}-audit{n}.time'),Path(f'evidence/{k}_regression{n}_check.json')]:
  if p.is_file():z.write(p)
PY
