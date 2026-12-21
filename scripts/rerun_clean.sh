#!/bin/sh
# run_sealed.sh sequence with a fresh venv, empty tiktoken cache and no credentials; tag "rerun".
set -eu
PKG=.
PY="$PKG/environment/.venv-rerun/bin/python"
FRESH="$PKG/private/rerun-fresh"
CLEAN="command env -i HOME=$HOME PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin LANG=en_US.UTF-8 TIKTOKEN_CACHE_DIR=$FRESH/tiktoken PYTHONPYCACHEPREFIX=$FRESH/pycache PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1"
cd ../../toolkit
$CLEAN python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm.py" --dataset banking77 --arm lc --budget low --qi 20-99 --repeats 5 --out rerun-banking77-lc-low
$CLEAN python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm.py" --dataset banking77 --arm bm25 --budget low --qi 20-99 --repeats 5 --out rerun-banking77-bm25-low
$CLEAN python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm.py" --dataset clinc150 --arm lc --budget low --qi 0-99 --repeats 5 --out rerun-clinc150-lc-low
$CLEAN python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm.py" --dataset clinc150 --arm bm25 --budget low --qi 0-99 --repeats 5 --out rerun-clinc150-bm25-low
$CLEAN "$PY" "$PKG/scripts/analyze.py" --out rerun \
  --pair banking77 "results/runs/rerun-banking77-lc-low" "results/runs/rerun-banking77-bm25-low" \
  --pair clinc150 "results/runs/rerun-clinc150-lc-low" "results/runs/rerun-clinc150-bm25-low"
