#!/bin/bash
# For this capture only. Work on a fresh copy to preserve the original blind test.
source "$(dirname "$0")/env.sh"
if [ -e evaluation/freeze.json ]; then echo 'Archive already frozen. Run this script in a new folder containing agent/ and input/source.mcap.' >&2; exit 2; fi
for job in decode extra6 stereo6 anchors axes bottles segment fit6; do "$P" "agent/$job.py"; done
cp survey.jpg evidence/survey.jpg
for stage in initial polished final detail; do bash agent/build6.sh "$stage"; done
"$P" agent/inspect11.py
"$P" agent/chronology.py
"$P" agent/usd6.py detail
"$I" agent/verify6.py detail
"$P" agent/cards6.py detail
"$P" agent/reserve2.py
bash agent/surface.sh
"$I" agent/verify6.py surface
"$P" agent/cards6.py surface
bash agent/sim6.sh
echo 'Reconstruction only. Original judgments and blinded scores are archival records.'
