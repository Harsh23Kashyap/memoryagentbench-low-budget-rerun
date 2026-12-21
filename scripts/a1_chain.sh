#!/bin/sh
# Orchestration only (not sealed): wait for the window check, run amendment 1 main, build the fresh venv, run the clean rerun.
set -u
PKG=.
ts() { date "+%Y-%m-%dT%H:%M:%S%z"; }
while kill -0 "$1" 2>/dev/null; do sleep 15; done
echo "[$(ts)] window check finished"
echo "[$(ts)] start main-a1"; sh "$PKG/scripts/run_sealed_a1.sh" main-a1; echo "[$(ts)] end main-a1 exit $?"
echo "[$(ts)] build .venv-a1rerun"
cd "$PKG/environment" && command env -i HOME="$HOME" PATH=/opt/homebrew/bin:/usr/bin:/bin UV_PROJECT_ENVIRONMENT=.venv-a1rerun \
  /opt/homebrew/bin/uv sync --frozen --no-cache > "$PKG/results/logs/a1-venv-build.log" 2>&1; echo "[$(ts)] venv exit $?"
echo "[$(ts)] start rerun-a1"; sh "$PKG/scripts/rerun_clean_a1.sh"; echo "[$(ts)] end rerun-a1 exit $?"
