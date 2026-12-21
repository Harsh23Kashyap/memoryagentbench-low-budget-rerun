#!/bin/sh
# Amendment 1 sequence (AMENDMENT-1.md). Usage: sh scripts/run_sealed_a1.sh main-a1
set -eu
TAG="$1"
PKG=.
PY="$PKG/environment/.venv/bin/python"
cd ../../toolkit
for DS in nlu trec_coarse trec_fine; do
  for ARM in lc bm25; do
    PRT_SHARED_MODEL=1 PRT_HEAVY_GB=6 python3 -m prt heavy -- "$PY" "$PKG/scripts/run_arm_a1.py" --dataset "$DS" --arm "$ARM" --budget low --qi 0-99 --repeats 5 --out "$TAG-$DS-$ARM-low"
  done
done
"$PY" "$PKG/scripts/analyze.py" --out "$TAG-new" \
  --pair nlu "results/runs/$TAG-nlu-lc-low" "results/runs/$TAG-nlu-bm25-low" \
  --pair trec_coarse "results/runs/$TAG-trec_coarse-lc-low" "results/runs/$TAG-trec_coarse-bm25-low" \
  --pair trec_fine "results/runs/$TAG-trec_fine-lc-low" "results/runs/$TAG-trec_fine-bm25-low"
BASE=main
[ "$TAG" = "rerun-a1" ] && BASE=rerun
"$PY" "$PKG/scripts/analyze.py" --out "$TAG-pooled" \
  --pair banking77 "results/runs/$BASE-banking77-lc-low" "results/runs/$BASE-banking77-bm25-low" \
  --pair clinc150 "results/runs/$BASE-clinc150-lc-low" "results/runs/$BASE-clinc150-bm25-low" \
  --pair nlu "results/runs/$TAG-nlu-lc-low" "results/runs/$TAG-nlu-bm25-low" \
  --pair trec_coarse "results/runs/$TAG-trec_coarse-lc-low" "results/runs/$TAG-trec_coarse-bm25-low" \
  --pair trec_fine "results/runs/$TAG-trec_fine-lc-low" "results/runs/$TAG-trec_fine-bm25-low"
