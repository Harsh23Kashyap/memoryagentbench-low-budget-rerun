#!/bin/sh
# Usage: sh scripts/run_sealed.sh main|rerun
set -eu
TAG="$1"
PKG=.
PY="$PKG/environment/.venv/bin/python"
cd ../../toolkit
python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm.py" --dataset banking77 --arm lc --budget low --qi 20-99 --repeats 5 --out "$TAG-banking77-lc-low"
python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm.py" --dataset banking77 --arm bm25 --budget low --qi 20-99 --repeats 5 --out "$TAG-banking77-bm25-low"
python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm.py" --dataset clinc150 --arm lc --budget low --qi 0-99 --repeats 5 --out "$TAG-clinc150-lc-low"
python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm.py" --dataset clinc150 --arm bm25 --budget low --qi 0-99 --repeats 5 --out "$TAG-clinc150-bm25-low"
"$PY" "$PKG/scripts/analyze.py" --out "$TAG" \
  --pair banking77 "results/runs/$TAG-banking77-lc-low" "results/runs/$TAG-banking77-bm25-low" \
  --pair clinc150 "results/runs/$TAG-clinc150-lc-low" "results/runs/$TAG-clinc150-bm25-low"
