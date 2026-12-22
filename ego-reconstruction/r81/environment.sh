#!/bin/bash
export BLENDER="${BLENDER:-/opt/blender/blender}" SIM_PY="${SIM_PY:-/opt/conda/bin/python}"
export PYTHONPATH="$PWD/deps:$PWD/sam2-main:$PWD/src"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=5 OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
export EGO_DECISIONS="$PWD/patches"
unset PYTHONOPTIMIZE
