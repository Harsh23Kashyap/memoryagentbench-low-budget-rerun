# Taste review: the two-windows study site

Kit: tasteskill 2.5.1 ($UI/site/taste/GUIDE.md and its five references: copy.md, copy-voice.md, system.md, layout-v4.md, sections.md; GUIDE.md read in full again on 2026-12-14). Kind tech (page type software, site-kind tech). Gate armed before markup on 2026-12-09 at 03:03 UTC:

    node $UI/site/taste/scripts/gate.mjs --start dist/index.html --root dist --kind tech --category "MemoryAgentBench reproduction study" --primary "Compare the two agents"

## GATE line

    GATE: PASS

That is the fix round 1 resume build's result (2026-12-15, 05:57 IST, section "Fix round 1 resume build" at the end): round 1 of a build armed with `--new`, 0 open FAIL, 24 WARN, 0 waivers. Before it, the amendment 2 final build's result (2026-12-15, 05:05 IST, section "Amendment 2 build" at the end): round 1 of a build armed with `--new` after the C20 rewording, 0 open FAIL, 24 WARN, 0 waivers. Before it, the fix round 1 build's result (2026-12-15, 02:43 IST, section "Fix round 1 build"): round 1 of a build armed with `--new` and the category "MemoryAgentBench replication study" (ruling 1 framing), 0 open FAIL, 22 WARN, 0 waivers. Before it, the fifth build's result (2026-12-14 17:42 UTC, sections "Third and fourth builds" and "Fifth build" at the end): round 1 of a build armed with `--new`, 0 open FAIL, 25 WARN, 0 waivers. The second build's `GATE: OPEN 2 (rounds used up)` and the first build's history follow unchanged.

Round history (.taste-skill/gate.json): round 1, 2026-12-09 09:33 UTC, `GATE: FAIL 56`; round 2, 2026-12-14 02:03 UTC, `GATE: FAIL 4`; round 3, 2026-12-14 02:28 UTC, `GATE: OPEN 2 (rounds used up)`. Waivers: 0 (.taste-skill/waivers.json does not exist). The OPEN closed the build (build.json renamed to build.done.json), so a later `gate.mjs` call prints `GATE: OFF (no build active)`. To show the final build still holds the round 3 result, the gate's own checks were run by hand on it after the last fix (2026-12-14 02:53 UTC): `consistency.mjs --quick --widths 1440,390` gives the same 2 FAIL (both below) and 0 FAIL at 1440; `assets/layout/check.mjs` at 1440x900, 1024x768, 820x1180, 768x1024 and 390x844 gives no findings at any size; copy-lint gives 0 FAIL.

## The 2 open items

Both are one finding, `section-gaps` at 390 px: the space between the paper and rerun sections (475 px) and between the mechanism and explorer sections (442 px) is more than 25% over the median gap (165 px).

Cause and conflict: on a phone the paper, rerun and mechanism sections each carry a data table, an interval chart or the Table 18 figure plus its method text, about 1.4 to 1.6 phone screens. The layout checker (house rule 3, one section per screen) then requires each to be exactly two screens (`--hm: 2`), and an unfilled two-screen section leaves its tail empty, which is the gap this check measures. Cutting the tables, the chart encoding notes or the denominators to fit one phone screen would drop numbers the page has to show from claims.json; shrinking the gap makes the layout checker's `neighbour` and `screen-height` findings come back (round 2 had both). Research-site need: the paper half and our half each show their evidence on the phone, not a summary.

## Deal and plan

- Line 1, kind: tech.
- Line 2, deal: hero `centred` (deal.mjs, software with ui); nav `nav-cards` re-dealt to `nav-centre` because the page has no photographs for panel cards; footer `footer-columns`; close `close-word`; rhythm `dark-band` (the mechanism section); buttons `tonal`; mark `arc`; moment `word-highlight` (moments.mjs pick, seed 6f871e33). Palette and type come from the /ui brand steps instead of `start.mjs deal`, because the accent has to pass the design registry (claimed, CIEDE2000 16.4 from the nearest entry); a cool slate ramp, no violet.
- Voice card: technical-dry; exact, not cold; sure, not loud; "we" for the rerun, the agents as subjects in result lines; house words: long context, BM25 top-1, window, match, repeat, question.
- Sections and screens at 1440x900 (all exact, measured): hero 1, paper 1, rerun 1, statement moment 1, mechanism on the dark band 1, explorer 2, checks, limits and sources 1, footer.closing with the close-word 1.

## What rounds 2 and 3 fixed (2026-12-14)

- Hero rebuilt to the kit's structure (`.wrap > .hero-text > .hero__c` plus the window), h1 now names the category ("MemoryAgentBench reproduction: BM25 against long context", 6 words), window marked `data-ui` so it counts as the hero's picture; on phones the secondary button and the two result lines step out so the hero fits 844 px; on short desktop screens (768 px tall) the fact line and result lines step out.
- Every h2 names its own setting with a number or a part (Table 18, 180 questions, 69 questions, the reproduction study); the statement is now the section's h2.
- Explorer rebuilt on the 12-column grid: filters and a paged list (6 questions a page, Previous and Next) in columns 1 to 6, the detail from column 7 on the page's one split line; no scrolling list, so the overlap-text, cut-text and content-overflow findings are gone; repeat rows, legend and actions are full-column rows; the selected question uses ink on card at 4.5:1 or more.
- Disclosures: native markers replaced by a Lucide chevron after the text, so every summary starts on its column line; closed disclosures take no layout space.
- `main:focus` outline rule removed; nav links hide below 1280 px so the bar never wraps; footer columns start on the split line; the footer bottom padding matches the sections.

## Copy-lint (dist/index.html, final build)

0 FAIL, 2 WARN, both kept:
- copy-stat-strip, the four-group table of the mechanism section. Every figure is a claims.json display value, and the table is the evidence for the heading above it.
- copy-footer-signoff, "Built by Harsh Kashyap with Claude Code assistance." The footer disclosure is a required line on every study site.

## Other house-rule conflicts kept on purpose (not gate FAILs)

1. House rule 1 (no caption under a visual): the interval charts and the Table 18 figure carry one encoding note each (what the shaded band and the open diamond are, which quantity each mechanism row shows). Required by the dataviz rules; the gate did not flag it.
2. Numbers in tables and strips, chart axis and value labels: every number comes from claims.json (`prt gate site` PASS).
3. The redaction note: now a visible line under the explorer's lead, beside the text it describes.
4. Provenance (sources and licences, the evidence disclosure) and the footer disclosure.
5. The explorer section carries `data-screen="free"`, the layout checker's documented switch for a section that skips the screen-count rules. At 1440 it is exactly two screens anyway (measured 1,800 px); on a phone the working application (filters, a page of questions, two windows with 10 answers, replay and download) is about 3.7 screens and cannot be cut to two without removing a part the study must show.

## Checker, layout and perf on the final build

- layout check.mjs: no findings at 1440x900, 1024x768, 820x1180, 768x1024, 390x844.
- perf.mjs: 0 FAIL, 2 WARN (host CPU load 21% before and 56% after; timing verdicts capped at WARN on a busy host). LCP p.hero__lead, layout shift 0.000, 0 WebGL contexts, 0 broken requests.
- Not run: the full five-width `consistency.mjs` (it waited 9 min 50 s in the shared browser queue on 2026-12-14 and was stopped by its own timeout before it started). Command: `cd website && node $UI/site/taste/scripts/consistency.mjs dist/index.html --root dist --widths 1440,1024,820,768,390 --rhythm-widths 1440,820,768,390 --profile .taste-skill/chrome-check --page tech --category "MemoryAgentBench reproduction study" --primary "Compare the two agents"`.

## Second build: amendment 1 on the page (2026-12-14)

Armed with `gate.mjs --start dist/index.html --new --root dist --kind tech --category "MemoryAgentBench reproduction study" --primary "Compare the two agents"`. Changes: a section for the sealed five-set amendment (heading "The sealed amendment on 480 questions from five sets", a per-set table, an interval chart drawn from data.json with 7 rows, a disclosure with the window check and both parses); the statement is now the held-out result (+12.5 on 99 questions); the mechanism chart shows held-out, five-set and sealed-180 rows; a "Five sets" link in the nav and footer; the hero lead names the amendment's pooled gap.

Rounds (logs in .checks/gate-a1-r1.log, gate-a1-r2.log, gate.log):
- Round 1: `GATE: FAIL 5 (round 1 of 3)`. hero-screen, hero-fold and hero-maxchars were one cause: the longer lead pushed the hero to 903 px on a 900 px screen. Fixed by cutting the lead to one clause per result. The other 2 were section-gaps at 390 px.
- Between rounds, `--quick` (not a round): `GATE: QUICK 2`, the 2 section-gaps only.
- Round 2: `GATE: FAIL 2 (round 2 of 3)`. Then the five-set table on phones: 14 px type and the interval on its own unbroken line, so no cell wraps into three lines.
- Round 3: `GATE: OPEN 2 (rounds used up)`. Waivers: 0.

The 2 open items, both `section-gaps` at 390 px: paper to rerun 472 px and rerun to five sets 552 px, against a median of 201 px. Same cause and research-site reason as the first build's open items above: each of these sections carries a table or interval chart plus its method text, 1.3 to 1.8 phone screens, so the screen-count rule pads it to exactly two screens and the unfilled tail is the gap. The mechanism to explorer gap of the first build no longer fails.

Copy-lint on the final build: 0 FAIL. Layout check at 1440x900, 1024x768, 820x1180, 768x1024 and 390x844: no findings. perf.mjs: 0 FAIL, 0 WARN, LCP p.hero__lead.

The full five-width consistency check, unrun in the first build, ran this time (`consistency.mjs dist/index.html --root dist --widths 1440,1024,820,768,390 --rhythm-widths 1440,820,768,390 ...`, .checks/consistency.log; its crops and report.json moved to the package's private folder because they hold local paths): `60 FAIL 84 WARN`. By check: section-height 41, one-section 8, section-gaps 3, row-lines 3, section-air 2, off-grid 2, container-edges 2, heading-scale 1. By width: 1440 6, 1024 2, 820 16, 768 16, 390 20. The 6 at 1440 are all section-height "with every answer and tab open": opening a disclosure makes its section taller than its screens. The package standard requires those disclosures (methods, limits, evidence, sources), so this conflict is kept. Most of the 820 and 768 FAILs are sections that are 1.2 to 2.3 tablet screens (five sets, mechanism, explorer, methods, footer); the gate itself checks 1440 and 390 only, and those tablet heights were not fixed in this build. They are open for a later build round, not waived.

## Third and fourth builds: claims round and phone section heights (2026-12-14, evening)

Why: the writer stage changed claims.json (C10 now says "second implementation", C25 says "sealed outcome (a)", C30 adds the amendment control accuracies), so the site was rebuilt from claims.json, and the two open section-gaps of the second build were worked on instead of carried.

Armed twice with `node $UI/site/taste/scripts/gate.mjs --start dist/index.html --new --root dist --kind tech --category "MemoryAgentBench reproduction study" --primary "Compare the two agents"`: at 16:20 UTC (third build) and again at 16:59 UTC after the phone chart-label fix (fourth build), because a PASS closes its build.

Changes:
- Data rebuilt from claims.json (30 claims); build/check_projection.py now also recomputes C30 (54.6% and 55.7%, question-weighted over the 480) from the projected per-set accuracies.
- Methods paragraph says "A second implementation written without the study's code" (C10); its h3 is "Checks on the sealed run and the amendment", because the column holds both runs' checks.
- Hero lead: "On 99 held-out questions, the agent whose window alone holds the gold-label nearest example wins by 12.5 (+4.2 to +20.6)", so the subject of "wins" is named (an earlier "that agent" version pushed the phone hero 6 px past the fold; this wording is 3 characters shorter than the original).
- Mechanism: a sixth chart row, held-out concordant (-3.9, 201 questions), so held-out, five-set and sealed-180 rows exist for both groups; the paragraph adds "-3.9 (-9.7 to +2.2) on the 201 held-out ones" (C25).
- Phone (under 640 px): body 16 px (on the 1.25 scale; UI-SPEC row updated), h2 margin 32 px, the rerun table margin 16 px, chart rows 48 px (on the spacing scale; were 44). The paper and rerun sections drop `--hm: 2` and grow to 1,242 and 1,252 px (1.47 and 1.48 screens at 844), which the layout checker accepts as a grown phone section (content 88% of the section, one frame, no neighbour). The phone chart puts "paper +9.0" in the BANKING77 row label instead of a second text line that crowded it.

Measured at 390x844 (tools/measure.mjs, a development aid): paper 1,242, rerun 1,252, five sets 1,688, mechanism 1,688 with a 126 px tail, explorer 3,103, methods 1,198.

Results on the fourth build:
- `GATE: PASS` (round 1, .checks/gate-fourth-build-r1.log); the third build also gave `GATE: PASS` in round 1 (.checks/gate-third-build-r1.log). Before arming, `consistency.mjs --quick --widths 1440,390` went from 2 FAIL (both section-gaps at 390) to 0 FAIL, 29 WARN.
- copy-lint: 0 FAIL, 2 WARN (copy-stat-strip and copy-footer-signoff, kept for the reasons above).
- Layout check at 1440x900, 1024x768, 820x1180, 768x1024, 390x844: no findings at any size.
- perf.mjs: 0 FAIL, 0 WARN; layout shift 0.000, 0 broken requests.
- Shots read: shots/1440.png, 820.png and 390.png (crops of the hero, rerun chart, mechanism and explorer). The 1440 hero leaves about 120 px of ground under the window; the gate's hero-fill passes and it is kept.

Gate WARNs kept (25, none blocking), the first five: scroll-reveal on the statement h2 (the dealt word-highlight moment), card-visual on the question list (rows of real questions, the application), copy-headings on the methods h3, copy-buttons on "Previous questions" (a pager control), stagger on the rerun table.

## Five-width consistency check, and the fifth build (2026-12-14, 17:13 to 17:42 UTC)

The full check ran on the fourth build (`consistency.mjs dist/index.html --root dist --widths 1440,1024,820,768,390 --rhythm-widths 1440,820,768,390 ...`, .checks/consistency-5w.log, 25 min timeout; the step inside tools/browser_checks.sh hit its own 600 s timeout and left an empty log): `56 FAIL 68 WARN` (the second build gave 60 FAIL 84 WARN). By width: 1440 6, 1024 2, 820 13, 768 19, 390 16. By check: section-height 39, one-section 9, section-gaps 4, section-air 4, over 4, off-grid 3, heading-scale 2, container-edges 2.

- 1440: all 6 are section-height "with every answer and tab open": opening a disclosure grows its section. The disclosures (method, both parses, evidence, limits, sources) are required by the package standard, so this conflict is kept.
- 1024: heading-scale, the h2 (32 px) as large as the short-screen h1 (32 px). Fixed in the fifth build: the short-screen h1 is 40 px, with the button row margin 16 px and the hero bottom padding 48 px so the hero still ends at 768 px (measured 768 of 768). The other 1024 FAIL is off-grid on the export button (23 px), kept: it is the second button of a full-width action row in the explorer.
- 820 and 768: section-height, section-gaps and section-air on five sets, mechanism, explorer and methods. Cause: the tablet rule that gives #five-sets, #mechanism and #methods two screens (`--h: 2` from 640 to 1023 px) leaves long empty tails at 1180 and 1024 px tall; without it the same sections are 1.2 to 1.5 tablet screens, which section-height also fails. The gate checks 1440 and 390 only and the layout check passes at 820x1180 and 768x1024; these tablet items stay open for a later build, not waived.
- 390: mostly the same "every answer and tab open" section-height, plus container-edges on the phone nav (the name only, no button, so it does not reach the right wrap line; the button is hidden under 640 px so the bar never overflows).

Fifth build: armed with `--new` at 17:35 UTC after the h1 fix. copy-lint 0 FAIL, 2 WARN; layout check no findings at the 5 sizes; perf.mjs 0 FAIL, 2 WARN (host CPU load 84 and 86% from other packages' jobs, so timing verdicts are capped at WARN); verify.mjs PASS 0 failures 0 warnings; `GATE: PASS` in round 1 (.checks/gate-fifth-build-r1.log); QA PASS 42 of 42. The five-width check was not rerun on the fifth build (25 min in the shared browser lane); command: `cd website && node $UI/site/taste/scripts/consistency.mjs dist/index.html --root dist --widths 1440,1024,820,768,390 --rhythm-widths 1440,820,768,390 --profile .taste-skill/chrome-check --page tech --category "MemoryAgentBench reproduction study" --primary "Compare the two agents"`.

## Fix round 1 build (2026-12-15, 02:30 to 02:45 IST)

Content: the page carries the fix round claims (39 in claims.json; C21, C24, C25 reworded; C31 to C39 new): local-backbone replication framing, BANKING77 +6.3 (-5.3 to +18.0) as the only Table 18 comparison, the 29.0-point level miss stated as failed before the run, "+9.0 lies above" gone, "scores 12.5 points higher on average" in place of "wins by", outcome (a) failed, the 28, 63 and 8 of 99 counts, the context-clustered intervals, the router bounds and amendment 2 stated as running with no result. An earlier pass of this stage (00:46 to 01:12 IST) made those edits and reached `GATE: PASS` and QA PASS but wrote no record; this build adds three changes on top:
- Setting named in the heading: the mechanism h2 grey half is now "An association; outcome (a) on all 480 failed", the paragraph says "the 312 of all 480 questions", and the router disclosure says "what a router could gain on 480", so no claim about the 480 sits under a heading that names only the 99.
- Chart labels: on the desktop and tablet interval charts the "-17.8" value label started 3 px left of the zero line, which cut its minus sign (read in .site-verify desktop-dark-s06-mechanism.png). A negative value whose label would start within 40 px left of zero now starts 6 px right of it; value labels and the phone chart's row labels get a 4 px halo in the panel colour so grid lines never run through text.
- Re-armed: `node $UI/site/taste/scripts/gate.mjs --start dist/index.html --new --root dist --kind tech --category "MemoryAgentBench replication study" --primary "Compare the two agents"`.

Checks on this build (logs in .checks/, browser steps through `PRT_LANE=browser PRT_HEAVY_GB=2 python3 -m prt heavy -- bash tools/browser_checks.sh ...`):
- copy-lint: 0 FAIL, 2 WARN (copy-stat-strip, copy-footer-signoff, kept for the reasons above).
- consistency.mjs --quick at 1440 and 390: 0 FAIL, 26 WARN.
- Layout check at 1440x900, 1024x768, 820x1180, 768x1024, 390x844: no findings.
- Shots read: shots/tiles desktop and mobile sections 03, 05 and 06, .site-verify contact sheet, desktop-light fold, mobile-light fold, desktop-light five-sets and explorer, desktop-dark and mobile-light mechanism; qa/screenshots/phone-text-250.png and tablet-text-200.png (crops of the top and the mechanism section): text reflows, nothing clipped, the moved label reads "-17.8" clear of the zero line.
- `GATE: PASS` (round 1, .checks/gate.log), 22 WARN, the first five as before.
- The five-width consistency check was not rerun (25 min in the shared browser lane); command as in the fifth-build section.


## Amendment 2 build (2026-12-15, 04:25 to 05:00 IST)

Content: rebuilt from claims.json (48 claims; C5 reworded, C37 now the run record, C40 to C48 new). The hero lead now carries the amendment 2 result (removal +12.3, +6.3 to +18.8; insertion +2.2, -0.2 to +5.1) and the hero fact line the BANKING77 comparison, replacing the false "Running now ... no result yet" line. The statement note gives the amendment 2 outcome and the sealed reading (b) in place of "still running". A new one-screen section, #intervention, between the statement and the mechanism band, holds the accuracy table after each edit (C48), the two effects with both intervals, the decoy share, a disclosure with the subgroups (C44), the checks (C45, C46) and the limits, and a dot-and-interval chart drawn from results/analysis-a2-main.json through data.json (project_data.py projects it only after the amendment 2 validation passed with unchanged inputs and the rerun matched). The methods column drops the upstream items from "What was not run" and the evidence disclosure carries the upstream check (C47). data.json carries the reworded C5.

Chart signs: the first draft showed the removal total as "unedited minus nearest" (+16.6) beside "distant minus unedited" (-4.2); both now read "edited minus unedited" (-16.6 and -4.2), read in the 1440 crop.

Checks (logs in .checks/, browser steps through `PRT_LANE=browser PRT_HEAVY_GB=2 python3 -m prt heavy -- bash tools/browser_checks.sh ...`):
- slop_scan website/src website/index.html: 2 signs, 0 gating (the italic of the one quoted Table 18 sentence and its font import).
- verify.mjs --min-seo 60: `[verify] PASS: 0 failures, 0 warnings`.
- consistency.mjs --quick at 1440 and 390: first build 4 FAIL (section-height: #intervention 930 px at 1440, 30 px over one screen, which pushed the three sections below off the grid); the intro paragraph was cut to one sentence and the table headers carry the edit names, then 0 FAIL, 28 WARN. #intervention gets `--hm: 2` on phones and joins the tablet two-screen rule.
- Layout check at 1440x900, 1024x768, 820x1180, 768x1024, 390x844: no findings on the last build.
- Gate armed with `--new` (category "MemoryAgentBench replication study"). Round 1: `GATE: FAIL 2 (round 1 of 3)`, both neighbour at 390 (#paper framed with 128 px of #rerun, #methods framed with 304 px of the footer), caused by two longer paper-section definitions and a new visible methods paragraph. The definitions went back to their earlier text and the upstream-check paragraph moved into the methods evidence disclosure. Round 2: `GATE: PASS` (.checks/gate-fix1-a2-r2.log), 24 WARN, 0 waivers.
- Toolkit QA: `QA PASS: 42 passed, 0 failed` (Lighthouse mobile perf 97, desktop 100, a11y 100, CLS under 0.05).
- Shots read: shots/1440.png crops of the hero, the statement and #intervention, and shots/390.png crop of #intervention.
- The Chrome profile website/.taste-skill/chrome-check was deleted after the checks; Lighthouse HTML is in qa/site-verify-lighthouse/.
- Not rerun: the five-width consistency check (25 min in the shared browser lane); command as in the fifth-build section.
- Final build: C20 was reworded ("scores 28.8 points higher on average", not "wins ... by"), which changes data.json only. Rebuilt, re-armed with `--new`, then verify.mjs `[verify] PASS: 0 failures, 0 warnings`, `GATE: PASS` in round 1 (.checks/gate-fix1-a2-final-r1.log, 24 WARN, 0 waivers) and `QA PASS: 42 passed, 0 failed`. dist/data.json has no "wins" left. The Chrome profile was deleted again after the run.

## Fix round 1 resume build (2026-12-15, 05:35 to 06:20 IST)

Content (claims.json still 48 claims; C42 text reworded, numbers unchanged):
- #intervention h2 grey half: "Removal hurts; insertion does not reliably help" (was "insertion barely helps"), matching C41's interval of -0.2 to +5.1 and the findings wording; C42 in claims.json, CLAIMS.md and data.json reworded the same way.
- Hero lead names its setting: "On 99 held-out questions, taking the gold label off the nearest example costs 12.3 points more than taking it off a distant one (+6.3 to +18.8); adding it gains 2.2 (-0.2 to +5.1), not reliably." A first, longer draft pushed the hero to 864 px at 390x844 (layout check hero-fold FAIL); this text measures 844 of 844 (tools/measure.mjs), 768 of 768 at 1024x768.
- Methods h3 "Checks on the sealed run, amendment 1 and the released code" and "For amendment 1, a clean rerun" (was "the amendment"), so the column heading names every setting under it; amendment 2's own checks sit in #intervention.

Checks on the final build (logs in .checks/, browser steps through `PRT_LANE=browser PRT_HEAVY_GB=2 python3 -m prt heavy -- bash tools/browser_checks.sh ...`):
- slop_scan: 2 signs, 0 gating (the italic quote and its font import).
- verify.mjs --min-seo 60: `[verify] PASS: 0 failures, 0 warnings` (SEO 66: noindex on purpose until Harsh publishes; stated, not fixed).
- copy-lint 0 FAIL; consistency --quick at 1440 and 390: 0 FAIL, 28 WARN; layout check at 5 sizes: no findings.
- Gate armed with `gate.mjs --start dist/index.html --new --root dist --kind tech --category "MemoryAgentBench replication study" --primary "Compare the two agents"`; round 1 `GATE: PASS` (.checks/gate.log), 24 WARN, 0 waivers.
- Toolkit QA `QA PASS: 42 passed, 0 failed` (Lighthouse mobile perf 97, desktop 100, a11y 100, CLS 0.0004 and 0.009).
- registry-check: `PASS design registry`.
- Five-width consistency check, run in full this time (`timeout 2100 node $UI/site/taste/scripts/consistency.mjs dist/index.html --root dist --widths 1440,1024,820,768,390 --rhythm-widths 1440,820,768,390 --profile .taste-skill/chrome-check --page tech --category "MemoryAgentBench replication study" --primary "Compare the two agents"`, .checks/consistency-five-fix1.log): `62 FAIL 67 WARN` (fourth build: 56 FAIL 68 WARN). By width: 1440 6, 1024 1, 820 16, 768 23, 390 16. By check: section-height 38, one-section 8, section-gaps 7, section-air 6, off-grid 3, container-edges 2. The causes are the ones in the fifth-build section: at 1440 and 390 every FAIL of section-height is "with every answer and tab open" (the provenance, parse, checks and limits disclosures the package standard requires); 1024 is the export button's off-grid (second button of the explorer's action row); 820 and 768 are the tablet two-screen rule's empty tails plus the explorer filter row's third button off-grid. The extra 6 come from the #intervention section added in the amendment 2 build, which joins the tablet two-screen rule. Tablet items stay open for a later build, not waived; the gate (1440 and 390) and the layout check (all 5 sizes) pass.
- Read: .site-verify contact sheet, desktop-light and mobile-light folds, desktop-dark and mobile-light #intervention shots, and the top and amendment 1 to statement parts of qa/screenshots/phone-text-250.png (both read cleanly; tablet-text-200 checked at full-page scale).
- Chrome profile website/.taste-skill/chrome-check and dist/.taste-skill deleted after the checks; Lighthouse HTML is in qa/site-verify-lighthouse/ (website/.site-verify/lighthouse holds only the two JSON reports).
