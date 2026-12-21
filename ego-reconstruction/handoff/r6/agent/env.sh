#!/usr/bin/env bash
# Source only from a fresh staged workspace. No per-machine fallback paths.
set -euo pipefail
umask 077
export A=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export ASSETS="${EGO_DEPS:?Set EGO_DEPS to the private dependency directory}"
export P="${EGO_PYTHON:?Set EGO_PYTHON to the reconstruction interpreter}"
export I="${EGO_SIM_PYTHON:?Set EGO_SIM_PYTHON to the Newton interpreter}"
export C="${EGO_CACHE:-$A/cache}" BL="${BLENDER:-blender}"
export PYTHONPATH="$A/agent:$ASSETS/deps/sam2-src:$ASSETS/deps/mcap_fallback:$ASSETS/deps${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=5 PYTHONUNBUFFERED=1
export WARP_CACHE_PATH="$C/warp"
cd "$A"
mkdir -p "$C" input evidence evaluation results logs
if [[ -n "${PYTHONOPTIMIZE:-}" ]]; then echo 'Assertions must be enabled' >&2; return 1; fi
