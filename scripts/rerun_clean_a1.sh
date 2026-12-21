#!/bin/sh
# Amendment 1 clean rerun: run_sealed_a1.sh with the fresh venv, an empty tiktoken cache and no credentials; tag "rerun-a1".
set -eu
PKG=.
FRESH="$PKG/private/rerun-fresh-a1"
mkdir -p "$FRESH/tiktoken" "$FRESH/pycache"
command env -i HOME="$HOME" PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin LANG=en_US.UTF-8 \
  TIKTOKEN_CACHE_DIR="$FRESH/tiktoken" PYTHONPYCACHEPREFIX="$FRESH/pycache" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
  sh -c "sed 's#environment/.venv/bin/python#environment/.venv-a1rerun/bin/python#' $PKG/scripts/run_sealed_a1.sh > $FRESH/run.sh && sh $FRESH/run.sh rerun-a1"
