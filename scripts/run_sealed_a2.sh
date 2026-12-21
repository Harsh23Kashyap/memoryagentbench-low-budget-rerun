#!/bin/sh
# Amendment 2 sequence (AMENDMENT-2.md): screen, main, analysis. Usage: sh scripts/run_sealed_a2.sh [--resume]
set -eu
RESUME="${1:-}"
PKG=.
PY="$PKG/environment/.venv/bin/python"
cd ../../toolkit
if [ ! -f "$PKG/results/dev/a2-screen/done.json" ]; then
  if [ -d "$PKG/results/dev/a2-screen" ]; then R=--resume; else R=; fi
  PRT_SHARED_MODEL=1 PRT_HEAVY_GB=6 python3 -m prt heavy -- "$PY" "$PKG/scripts/run_a2.py" --edits results/prepared/a2-screen-edits.json --out a2-screen --repeats 1 --dev $R
fi
"$PY" "$PKG/scripts/screen_check_a2.py" results/dev/a2-screen
if [ ! -f "$PKG/results/runs/a2-main/done.json" ]; then
  if [ -d "$PKG/results/runs/a2-main" ]; then R=--resume; else R=; fi
  [ -n "$R" ] && [ "$RESUME" != "--resume" ] && { echo "results/runs/a2-main exists without done.json; rerun with --resume"; exit 2; }
  PRT_SHARED_MODEL=1 PRT_HEAVY_GB=6 python3 -m prt heavy -- "$PY" "$PKG/scripts/run_a2.py" --edits results/prepared/a2-edits.json --out a2-main --repeats 5 $R
fi
"$PY" "$PKG/scripts/analyze_a2.py" --run results/runs/a2-main --edits results/prepared/a2-edits.json --out a2-main
