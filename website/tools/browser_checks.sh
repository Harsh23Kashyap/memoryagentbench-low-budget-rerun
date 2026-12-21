#!/usr/bin/env bash
# All browser checks of the site stage in one heavy-queue admission; logs in website/.checks/<step>.log.
set -u
W="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
P="$(cd "$W/.." && pwd)"
UI="$HOME/.claude/skills/ui"
T="$UI/site/taste"
TK="$(cd "$P/../../toolkit" && pwd)"
CAT="MemoryAgentBench replication study"
ACT="Compare the two agents"
PROF=.taste-skill/chrome-check
mkdir -p "$W/.checks"
steps=("$@"); [ ${#steps[@]} -eq 0 ] && steps=(share verify quick gate qa)
log() { echo "[$(date +%H:%M:%S)] $*"; }
cd "$W"
for s in "${steps[@]}"; do
  log "start $s"
  case "$s" in
    share)
      npm run build > .checks/build.log 2>&1 && node tools/shots.mjs --share > .checks/share.log 2>&1 && npm run build >> .checks/build.log 2>&1
      node tools/shots.mjs "$W/.shots/dev" 1440 390 > .checks/shots.log 2>&1 ;;
    verify)
      node "$UI/site/verify.mjs" --project "$W" --min-seo 60 --out "$W/.site-verify" > .checks/verify.log 2>&1
      mkdir -p "$P/qa/site-verify-lighthouse" && mv -f "$W"/.site-verify/lighthouse/*.html "$P/qa/site-verify-lighthouse/" 2>/dev/null ;;
    taste)
      node "$T/scripts/copy-lint.mjs" dist/index.html --kind tech > .checks/copy-lint.log 2>&1
      timeout 600 node "$T/scripts/consistency.mjs" dist/index.html --root dist --widths 1440,1024,820,768,390 --rhythm-widths 1440,820,768,390 --profile "$PROF" --page tech --category "$CAT" --primary "$ACT" > .checks/consistency.log 2>&1
      timeout 300 node "$T/assets/layout/check.mjs" --url dist/index.html --root dist --profile "$PROF" --sizes 1440x900,1024x768,820x1180,768x1024,390x844 --shots shots/layout > .checks/layout.log 2>&1
      for w in 1440 1024 820 768 390; do node "$T/scripts/shoot.mjs" --url dist/index.html --root dist --w "$w" --out "shots/$w.png" --profile "$PROF" > ".checks/shoot-$w.log" 2>&1; done
      node "$T/scripts/perf.mjs" dist/index.html --root dist --profile "$PROF" > .checks/perf.log 2>&1 ;;
    quick)
      node "$T/scripts/copy-lint.mjs" dist/index.html --kind tech > .checks/copy-lint.log 2>&1
      timeout 600 node "$T/scripts/consistency.mjs" dist/index.html --root dist --quick --widths 1440,390 --profile "$PROF" --page tech --category "$CAT" --primary "$ACT" > .checks/consistency-quick.log 2>&1
      timeout 300 node "$T/assets/layout/check.mjs" --url dist/index.html --root dist --profile "$PROF" --sizes 1440x900,1024x768,820x1180,768x1024,390x844 --shots shots/layout > .checks/layout.log 2>&1
      for w in 1440 820 390; do node "$T/scripts/shoot.mjs" --url dist/index.html --root dist --w "$w" --out "shots/$w.png" --profile "$PROF" > ".checks/shoot-$w.log" 2>&1; done ;;
    gate)
      node "$T/scripts/gate.mjs" dist/index.html --root dist > .checks/gate.log 2>&1 ;;
    qa)
      (cd "$TK/qa" && node qa.mjs "$P") > .checks/qa.log 2>&1 ;;
  esac
  log "end $s (exit $?)"
done
