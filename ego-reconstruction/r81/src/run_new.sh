#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
source env.sh
root=$PWD
for k in cup sponge;do
 cd "$root/$k"
 if [ "$1" = v0 ];then
  mkdir -p recipes
  cp ../src/$k.recipe.json recipes/v0.json
  python3 ../src/propose.py "$k"
 fi
 "${BLENDER:-/opt/blender/blender}" -b -t 12 --factory-startup --python-exit-code 14 -P ../src/studio.py -- "$1" "$2" >logs/"$1_$2" 2>&1 || { tail -20 logs/"$1_$2";exit 1; }
done
touch "$root/$1_$2.done"
