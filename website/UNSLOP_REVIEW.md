# Unslop review: the two-windows study site

Method: unslop by Damir Sokolovsky (CC BY 4.0, credited in THIRD_PARTY_NOTICES.md), read from $UI/unslop/GUIDE.md, references/signs.md and references/tokens.md on 2026-12-09, with the /ui slop rubric ($UI/app/slop_check.md) and the judgement rows of $UI/core/self-check.md. Mode: polish. The audit below found light slop on a page that already had a direction (UI-SPEC.md), so the palette, type, layout and signature stayed and only the audited signs were fixed.

## Direction

- Product: an independent rerun of the 4K-token comparison in MemoryAgentBench Table 18 (BM25 top-1 retrieval against a long-context agent), for the paper's authors and other memory-agent researchers who want to see what was rerun, how close it came, and check any of the 180 questions.
- Character: exact, patient, plain-spoken.
- World: an evaluation log printed on cool paper: ruled rows, tick marks, slate ink, two pen colours for the two agents.
- Moments: the context window strip of one saved question in the hero, and the interval charts of the paired gaps (the rerun and the mechanism), each colour meaning one agent or one estimate.
- Signature: the context window strip, one tick per labelled example an agent can see, gold-label examples tall, the closest example ringed and filled when it carries the gold label. It appears in the hero and the explorer only.

## Audit (signs found before the passes, from the code and the renders of the 09:45 to 10:19 build in .shots/)

| Group | Sign | Where |
|---|---|---|
| Spacing | Values off the 8/16/24/32/48/64/96 scale: 4px and 12px gaps and paddings | segmented controls, question list rows, footer links, score chips, nav links, repeat chips |
| Type | 12 font sizes (12, 13, 14, 15, 16, 17, 18, 20, 22, 25, 32, 50), a 12px label under the 13px floor | question ids, tables, nav, inputs, error and empty titles, question text |
| Type | h1 broke "4,096-" from "token" across lines | hero h1 at 1440 and 390 |
| Copy | A heading claimed more than the evidence ("The nearest example, mostly") while C7 says the match does not explain the whole edge | mechanism h2 |
| Copy | A chart title named one quantity ("gap for the agent with the match") over a row that is another (concordant, BM25 minus long context) | mechanism chart |
| Copy | A statement opened with a general rule ("Which agent answers a question depends on its own window") broader than its 69-question evidence | statement section |
| Copy | Figurative verbs ("sits inside", "levels sit below") and an unbacked aside ("as a 7B model should") | hero lead, rerun section |
| Details | Hover rules outside `(hover: hover) and (pointer: fine)` | nav links, segmented controls, question rows, footer links |
| Details | Strips in the hero did not redraw on resize | hero window |
| Visuals | og:image pointed at share.png, which did not exist | head |
| Components | Model outputs printed bare inside "Repeat 1: label: 65", two colons in a row | explorer repeat chips |

Not found: purple or neon palettes, gradients, glows, emoji, tracked capitals, pulsing loops, hype words, glass, card nesting.

## The nine passes

1. Spacing. Every margin, padding and gap moved onto the 8/16/24/32/48/64/96 scale: segmented control 8 gap and 8 padding, question rows 16 by 24 with an 8 by 16 grid gap, nav links 16px padding (48px targets), footer links 44px tall with 8px padding, repeat chips 16px sides, source rows 16px. Equal things share one size: every control 44px tall.
2. Color. No change: one cool neutral ramp from the accent (#496E79), three text roles (ink, muted, link), the accent only on the filled button, links and focus; the two series colours (#9A6326 long context, #3B6CB7 BM25) only in charts, keys and strips. Contrast is in design/tokens/contrast.txt and `prt contrast palette.json` (every pair ok).
3. Icons. No change: Lucide only (play, pause, download, rotate-ccw, circle-alert), 18px, stroke 2, currentColor, inside buttons. No decorative icons.
4. Copy. The hero lead says "lies inside that interval"; the rerun paragraph says both accuracies are lower than the paper's GPT-4.1-mini numbers and that the study compares the gap; the rerun heading's grey half says "Same direction, interval crosses zero"; the mechanism heading says "The nearest example, in part"; the statement names its setting first ("On the 69 questions where only one agent's window holds..."); the mechanism chart is titled "Gap by question group" and its note names the quantity of each row; model outputs are quoted. Every number on the page is still a claims.json display value (gate site PASS).
5. Type. Sizes cut from 12 to 8 steps: 13, 14, 16, 18, 20, 25, 32, 50 (plus the close-word name, a clamp, and the statement). Weights 400 and 500 only. Body 18px Spectral on desktop and phone (UI-SPEC exception: the text face has a small x-height). The h1 keeps "4,096-token" together with a non-breaking hyphen. Italic only on the one quoted sentence from the paper (slop_scan lists it as a non-gating sign; it is a quotation, not emphasis).
6. Layout. Sections and order unchanged. On a phone the five repeat chips sit two to a row instead of five stacked rows.
7. Details. Radii nested (segmented control 12 outside, 4 inside with 8 padding; chips at the control radius 8). Hover rules moved inside `(hover: hover) and (pointer: fine)`, so nothing depends on hover. The hero strips redraw on resize.
8. Visuals. No new visual; the strip stays the one bright element. A share card (public/share.png) is cut from the hero by tools/shots.mjs --share.
9. Motion. No change: the kit's hero entrance, the dealt word-highlight moment, the kit hover layer, and the user-started, finite, pausable replay in the explorer, all at rest under reduced motion.

## Rendered round 1 (13:17 to 15:05 on 2026-12-09)

Read: .site-verify/contact-sheet.jpg, the fold and the nine section shots of desktop-light, mobile-light and desktop-dark, and qa/screenshots (both enlarged-text shots). What they showed, and the fix for each:

- The full page measured 22,445 px at 1440 (25 screens) where the sections add up to about 9. Cause: 180 visually hidden spans inside the scrolling question list were positioned against the page, not the list, so they ran past the footer. This also produced the gate's overlap-text and cut-text findings and stalled the layout check. Fix: `.qlist { position: relative }`. After it: 8,141 px at 1440.
- Phone header: the nav button wrapped to three lines and overflowed the bar (`.btn` came after the hide rule). Fix: `.nav .nav__cta { display: none }` under 640 px.
- Phone repeat chips broke "Repeat 1: label: 65" over two lines. Fix: chips never wrap; under 640 px the word "Repeat" is read by screen readers only.
- The score pairs in the question list had no key. Fix: a sticky key line, "Correct of 5 repeats: long context, BM25".
- Phone charts scaled their labels to about 7 px. Fix: the chart keeps 480 px under 640 px and scrolls sideways inside a labelled, focusable region.
- verify.mjs: the statement moment put aria-label on a paragraph (axe aria-prohibited-attr); og:image, canonical, robots.txt and sitemap.xml were missing or local; the description ran to 188 characters. Fixes: `role="group"` on the statement, absolute URLs from SITE_URL (proposed name, see deployment/DEPLOYMENT_HANDOFF.md), robots.txt and sitemap.xml emitted by the build, a 154-character description.
- QA: the status line hidden as a 1 px box counted as squeezed text, and the phone chart labels did too; Lighthouse mobile scored 82 to 83 with the 340 KB data file competing with fonts on the simulated slow link. Fixes: the status line keeps its width when hidden, the charts scroll, the data file loads after the page load event, and the list rows use content-visibility.
- Taste gate: muted text at 6.1 to 6.5:1 where body text needs 7:1. Fix: muted #404A4D on light (7.3 to 8.8:1) and #BCC4C7 on dark (7.5 to 10.4:1); `main:focus` keeps the ring for keyboard focus.

## Slop check (app/slop_check.md), round 1, on the round 1 renders

Concept: an evaluation log printed on cool paper, two pen colours for two agents, the context window strip as the signature.

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 8 | The window strip in the hero and the explorer is drawn from saved run data; the rest is a plain report layout | none this round |
| T2 | 8 | Slate accent #496E79 beside an ochre series colour #9A6326 sits near the teal-with-orange look; both are muted and the ochre appears only in charts and keys | keep the ochre out of chrome |
| T3 | 10 | No gradients, glows or glass | none |
| T4 | 9 | One accent on the filled button, links and focus | none |
| T5 | 9 | The h1 leads each fold; one chart per section | none |
| T6 | 8 | Chart panels and the explorer frame are the only boxes; the list is rows | none |
| T7 | 8 | Centred hero (dealt), every later section left-aligned on the split grid | none |
| T8 | 6 | Gate: three disclosure summaries off the grid, the Limits column at x 744 against 732 elsewhere, explorer content off the page lines | columns moved onto the 24 px split gap; disclosures and explorer edges still open |
| T9 | 6 | Eight type sizes, more than about five | open: cut to 14, 16, 20, 32, 50 |
| T10 | 10 | Lucide only, one size, currentColor | none |
| T11 | 9 | Nested radii 12 outside, 4 inside | none |
| T12 | 8 | No hype; the gate asks for shorter h1 and h2 lines | open (house rule) |
| T13 | 4 | Phone header button overflowed the bar | fixed: hidden under 640 px |
| T14 | 10 | No illustration | none |
| T15 | 7 | Phone chart labels about 7 px | fixed: 480 px minimum with sideways scroll |
| T16 | 9 | Loading, Retry, error, empty and success states all tested by QA | none |
| T17 | 9 | Finite replay, paused in a hidden tab, static under reduced motion | none |
| T18 | 6 | Muted body text at 6.1 to 6.5:1 (gate measure) | fixed: 7.3:1 and up |

Worst three: T13 phone header, T18 muted body text, T8 edges. Verdict: ANOTHER PASS (T13 and T18 are B tells under 8). The three fixes are in the build that the final run checks; round 2 scoring needs those renders.

## Passes in round 2 (2026-12-14), on the round 1 worst three and the gate

1. Spacing. Explorer rebuilt on the 12-column grid: filters and the question list in columns 1 to 6, the detail from column 7 (x 732 at 1440, the page's one split line); repeat rows, legend and the two actions are full-column rows with 8 px gaps; disclosure text starts on its column line (chevron after the text).
2. Color. Unchanged ramp. The selected question is ink with card text; nothing else changed.
3. Icons. Lucide chevron-down (24 px) on every disclosure, chevron-left and chevron-right on the pager; one stroke, currentColor.
4. Copy. h1 "MemoryAgentBench reproduction: BM25 against long context"; each h2 names its setting with a number or a part; the statement is the moment's h2; the list scores read "long context 5, BM25 5" in words instead of hidden text; the not-run disclosure says the other three Test-Time Learning sets ran under a separately sealed amendment whose checks and write-up are not finished, so none of its numbers is on the page.
5. Type. Sizes cut from 8 to 6 on desktop: 14, 16, 18, 20, 32, 50 (phone h2 25, the close-word name a clamp). The 13 px labels moved to 14.
6. Layout. Hero to the kit structure; every section at 1440 exactly 900 or 1,800 px; phone sections one or two screens; the explorer list pages 6 questions at a time instead of scrolling inside a 1,040 px box.
7. Details. Closed disclosures take no layout space; focus rings kept everywhere (`main:focus` override removed).
8. Visuals. The hero window, the Table 18 figure and both interval charts are the section visuals (marked `data-ui`); the share card was cut again from the new hero.
9. Motion. Unchanged kit entrance, moment and hover layer; the 340 KB data file now waits for the end of the hero entrance (or 1.8 s), which took Lighthouse mobile in QA from 86 to 97.

## Slop check (app/slop_check.md), round 2, on the final renders

Screens read: .site-verify/contact-sheet.jpg and the fold and section shots of desktop-light, mobile-light and desktop-dark (2026-12-14 02:42 UTC build, then the final 02:50 build for the explorer), shots/1440.png and shots/390.png, qa/screenshots/tablet-text-200.png and phone-text-250.png.

Concept: an evaluation log printed on cool paper, two pen colours for two agents, the context window strip as the signature.

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | The window strip, drawn from saved run data, leads the hero and every explorer detail; the explorer is the study's own tool, not a generic dashboard | none |
| T2 | 8 | Slate accent with ochre and blue series colours; the ochre and blue appear only in keys, charts and strips | none |
| T3 | 10 | No gradients, glows or glass | none |
| T4 | 9 | One accent on the filled buttons, links and focus | none |
| T5 | 9 | One focal point per fold: the h1, the chart, the statement, the detail pane | none |
| T6 | 8 | The question list is a run of bordered buttons; flat, no shadow, one card style, needed as 44 px targets | none |
| T7 | 9 | Centred dealt hero, then left-aligned splits on one line | none |
| T8 | 9 | Layout check: no findings at 5 sizes; gate edge checks pass at 1440 | none |
| T9 | 8 | 6 sizes on desktop, weights 400 and 500, tabular figures in tables | none |
| T10 | 10 | Lucide only, one stroke, currentColor | none |
| T11 | 9 | Radii 8 controls, 12 panels, 20 frames | none |
| T12 | 9 | No hype; buttons a verb and an object; numbers with denominators | none |
| T13 | 9 | Targets 44 px; phone header holds the name only; no control under the bar | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Two series colours, each meaning one agent; the interval charts answer one question each | none |
| T16 | 9 | Loading, Retry, error, empty, paged and success states (QA steps and state checks) | none |
| T17 | 9 | One entrance, one dealt moment, finite replay with pause, static under reduced motion | none |
| T18 | 9 | Muted text 7.3:1 and up in light, 7.5:1 and up in dark (gate text-contrast pass); enlarged-text shots read cleanly after the list scores moved to their own row | none |

Screen scores: desktop-light 8, mobile-light 8, desktop-dark 8. Worst three: T2 (two series hues beside the slate accent), T6 (bordered list buttons), T9 (phone adds a seventh size). Verdict: PASS (every tell 8 or more, no B tell under 8).

## Self-check judgement rows ($UI/core/self-check.md)

- Reading measure: body text capped at 68ch (lead and paragraphs); the explorer detail column is 588 px.
- Type floor: h2 margin above (section padding) larger than below; display text at most 50 px; letter spacing no tighter than -0.04em (close-word name).
- Hover is a bonus: every hover rule sits inside `(hover: hover) and (pointer: fine)`; nothing is reachable by hover only.
- UI states: loading (status line and chart skeletons), error with Retry, empty search state with Clear the filters, disabled pager ends, success (export line) all render; QA tests missing data, corrupt data, denied storage and corrupt preferences.
- Edge cases (references/edge-cases.md): long question text wraps; 200% and 250% text pass QA's overflow and squeeze checks; keyboard order checked by QA (focus-order.json); reduced motion shows the static path.

## Final lines (after the last fix, in this order, 2026-12-14)

    slop_scan.py website/src website/index.html: 2 signs (0 gating *): type 2
    verify.mjs --min-seo 60: [verify] PASS: 0 failures, 0 warnings
    taste gate (round 3, the build's last round): GATE: OPEN 2 (rounds used up); a later call prints GATE: OFF (no build active), and the gate's own checks on the final build give the same 2 FAIL (TASTE_REVIEW.md)
    toolkit QA: QA PASS: 42 passed, 0 failed

The SEO score is 66 by design: the page carries `noindex` until Harsh publishes it, so Lighthouse's is-crawlable audit fails; the floor was lowered to 60 and the finding is stated, not fixed. The two slop_scan signs are the italic of the one quoted Table 18 sentence and its font import; it is a quotation, not emphasis.

## Second build, amendment 1 (2026-12-14), final lines in this order

- `python3 $UI/scripts/slop_scan.py dist/index.html`: `0 signs (0 gating *)`.
- `node $UI/site/verify.mjs --project website --min-seo 60` (prt heavy, browser lane): `[verify] PASS: 0 failures, 0 warnings`.
- `gate.mjs` round 3 of the second build: `GATE: OPEN 2 (rounds used up)`, both section-gaps at 390 px (TASTE_REVIEW.md).
- Toolkit QA: `QA PASS: 42 passed, 0 failed` (Lighthouse desktop 100, 100, 100, SEO 66 with noindex on purpose).

Slop check on the new parts, from the 1440 light and dark and 390 renders and the 200% text shot: the five-set section reuses the page's own table, interval chart and disclosure (no new component, no gradient, glass, glow or icon grid); its chart is drawn from data.json; every number has its denominator; the 200% text shot reflows without clipping. No tell from the round 2 scores moved down on these parts. The full T1 to T18 scoring was not redone for the whole page.

## Third round (2026-12-14 evening): claims rebuild and phone section heights

Re-read for this round: $UI/unslop/GUIDE.md (Direction, the nine passes, Do not, Checklist), the section list of references/signs.md and references/tokens.md, $UI/app/slop_check.md in full and $UI/core/self-check.md.

### Direction (unchanged, restated)

- Product: an independent rerun of the 4K-token BM25 against long-context comparison in MemoryAgentBench Table 18, extended to five Test-Time Learning sets under a sealed amendment, for the paper's authors and memory-agent researchers who want to check any question.
- Character: exact, patient, plain-spoken.
- World: an evaluation log printed on cool paper: ruled rows, tick marks, slate ink, two pen colours for the two agents.
- Moments: the context-window strip of one saved question in the hero, and the interval charts of the paired gaps, each colour meaning one agent or one estimate.
- Signature: the context-window strip (one tick per visible labelled example, gold-label examples tall, the nearest example ringed and filled when it carries the gold label), in the hero and the explorer only.

### The nine passes

1. Spacing. Phone chart rows 44 to 48 px (on the scale); phone h2 margin 32 px; the rerun table margin 16 px on phones; the paper and rerun sections grow with their content on phones instead of padding to two screens, so the 472 and 495 px empty tails are gone (gaps now 141 to 248 px at 390).
2. Color. No change: one cool neutral ramp, accent #496E79 only on the filled button, links and focus; ochre and blue only for the two agents in keys, strips and charts.
3. Icons. No change: Lucide only, one stroke, currentColor.
4. Copy. C10 wording ("A second implementation written without the study's code"); the methods h3 names both runs; the hero lead names who wins ("the agent whose window alone holds the gold-label nearest example wins by 12.5"); the mechanism paragraph adds the held-out concordant gap. Every number is a claims.json display value (`prt gate site` PASS). The humanizer rules (doc mode) were applied by hand to the five changed sentences: no hedges, no stock phrases, no dashes.
5. Type. Phone body 18 to 16 px, which puts it on the page's 1.25 scale; desktop sizes unchanged (14, 16, 18, 20, 32, 50); weights 400 and 500. Italic only on the one quoted Table 18 sentence (a quotation, not emphasis; slop_scan lists it as non-gating).
6. Layout. Sections and order unchanged. The mechanism chart gains its sixth row, so discordant and concordant each have held-out, five-set and sealed-180 rows.
7. Details. On phones the paper's +9.0 joins the BANKING77 row label instead of a second label line that crowded it.
8. Visuals. No new visual; the share card was cut again from the rebuilt hero.
9. Motion. No change: the kit entrance, the dealt word-highlight moment, the hover layer, the finite replay; all at rest under reduced motion (QA).

### Slop check (app/slop_check.md), round 3, on the final renders

Screens read: .site-verify/contact-sheet.jpg (16:33 UTC build), desktop-light and desktop-dark folds, mobile-light fold and the paper, mechanism and explorer section shots, desktop-dark mechanism, shots/1440.png, 820.png and 390.png (crops), qa/screenshots/phone-text-250.png and tablet-text-200.png (crops). Contrast is from the gate's text-contrast check and design/tokens/contrast.txt, not estimated from the PNGs.

Concept: an evaluation log printed on cool paper, two pen colours for two agents, the context-window strip as the signature.

First glance: desktop-light and desktop-dark read the h1, then the saved-example strip; the phone fold reads the h1, the lead with both results, one button and the strip whole above the fold. All three read as a study report with its own instrument, not a template.

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | Template swap fails: the strip and the per-question explorer only make sense for this run's saved windows | none |
| T2 | 8 | Slate accent with ochre and blue series colours; the two series colours appear only in keys, strips and charts | none |
| T3 | 10 | No gradients, glows or glass on any screen | none |
| T4 | 9 | One accent in the chrome (filled button, links, focus) | none |
| T5 | 9 | One focal point per fold; the statement is the largest type below the hero | none |
| T6 | 8 | The explorer's question list is a run of bordered rows (44 px targets, one style, no shadow) | none |
| T7 | 9 | Dealt centred hero, then left-aligned splits on one line; no greeting, no stat grid | none |
| T8 | 9 | Layout check: no findings at 5 sizes; gate edge checks pass at 1440 and 390 | none |
| T9 | 8 | 6 sizes on desktop, 400 and 500 weights, tabular figures in every table | none |
| T10 | 10 | Lucide only, one stroke, currentColor | none |
| T11 | 9 | Radii 8 controls, 12 panels, 20 frames, nested | none |
| T12 | 9 | No hype; buttons a verb and an object; every number with its denominator | none |
| T13 | 9 | Targets 44 px; phone header holds the name only; nothing under the bar (gate tap-size and collide pass at 320 and 390) | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Each interval chart answers one question; two series colours, each one agent; the band and the diamond explained once | none |
| T16 | 9 | Loading, Retry, error, empty, paged, disabled and success states (QA steps and state checks) | none |
| T17 | 9 | One entrance, one dealt moment, finite replay with pause, static under reduced motion | none |
| T18 | 9 | Muted text 7.3:1 and up in light, 7.5:1 and up in dark; both enlarged-text shots reflow without clipping | none |

Screen scores: desktop-light 8, mobile-light 8, desktop-dark 8. Worst three: T2 (two series hues beside the slate accent), T6 (bordered list rows), T9 (phone adds the 25 px h2 size). Verdict: PASS (every tell 8 or more, no B tell under 8).

### Self-check judgement rows ($UI/core/self-check.md)

- Reading measure: paragraphs capped at 68ch; Spectral body at line height 1.6.
- Type floor: section padding above each h2 larger than its margin below; display text at most 50 px; tracking no tighter than -0.04em.
- Hover is a bonus: every hover rule inside `(hover: hover) and (pointer: fine)`.
- UI states: loading, error with Retry, empty search, disabled pager ends and the export success line render; QA tests missing and corrupt data, denied storage and corrupt preferences.
- Edge cases (references/edge-cases.md): long question text wraps; 200% and 250% text pass QA; keyboard order checked by QA; reduced motion shows the static path.
- Every claim sits under a heading naming its setting: the sealed-180 table under "The rerun on 180 questions", the five-set table under "The sealed amendment on 480 questions from five sets", the held-out result in the statement and the mechanism section, both runs' checks under "Checks on the sealed run and the amendment".

After the slop check, the five-width consistency check found the short-screen h1 (32 px) no larger than the h2; the fifth build sets it to 40 px with tighter hero spacing (TASTE_REVIEW.md). That is a type change only; the T9 score stays 8.

### Final lines (after the last site fix, in this order, 2026-12-14 17:35 to 17:45 UTC, fifth build)

    slop_scan.py website/src website/index.html: 2 signs (0 gating *): type 2
    verify.mjs --min-seo 60: [verify] PASS: 0 failures, 0 warnings
    taste gate (fifth build, round 1): GATE: PASS
    toolkit QA: QA PASS: 42 passed, 0 failed

SEO is 66 by design (noindex until Harsh publishes); the floor was lowered to 60 and the finding is stated, not fixed. Lighthouse desktop CLS is 0.045 against QA's 0.05 limit.

## Fix round 1 (2026-12-15, 02:30 to 02:45 IST): ruling 1 wording on the page

Re-read for this round: $UI/site/taste/GUIDE.md sections 4 to 6, $UI/app/slop_check.md and $UI/core/self-check.md. An earlier pass of this stage (00:46 to 01:12 IST) put the fix round claims on the page and left no record; this section covers that content and the three changes made on top of it (TASTE_REVIEW.md, "Fix round 1 build").

### Direction (restated for the ruling 1 framing)

- Product: a local-backbone replication of the 4K-token BM25 against long-context comparison in MemoryAgentBench Table 18, with three more Test-Time Learning sets under a sealed amendment and a running label-swap test, for the paper's authors and memory-agent researchers who want to check any question.
- Character: exact, patient, plain-spoken.
- World: an evaluation log printed on cool paper: ruled rows, tick marks, slate ink, two pen colours for the two agents.
- Moments: the context-window strip of one saved question in the hero, and the interval charts of the paired gaps.
- Signature: the context-window strip, in the hero and the explorer only.

### The nine passes

1. Spacing. No change; the layout check finds nothing at 5 sizes.
2. Color. No change in tokens; value labels and phone row labels get a 4 px halo in the panel colour (var(--card)), so a grid or zero line never runs through text.
3. Icons. No change: Lucide only.
4. Copy. Ruling 1 wording throughout: "local-backbone replication" in the eyebrow and h1, BANKING77 +6.3 (-5.3 to +18.0) as the only Table 18 comparison, the level miss stated as failed before the run, "scores 12.5 points higher on average" in place of "wins by", outcome (a) failed, amendment 2 stated as running with no result. This round adds the 480 setting to the mechanism h2, paragraph and router disclosure. No "predicts", "wins by", "no reliable winner", "lies above" or "not tested in the paper" on the page (grep of index.html, src and public/data.json; "wins by" survives only inside the sealed claim C9 text that the export carries for provenance, not on screen). The humanizer rules (doc mode) were applied by hand to the changed sentences; slopscan on index.html is clean.
5. Type. No change (desktop 14, 16, 18, 20, 32, 50; weights 400 and 500).
6. Layout. No change in sections or order.
7. Details. The "-17.8" label no longer starts on the zero line (it starts 6 px right of zero).
8. Visuals. No new visual.
9. Motion. No change; all at rest under reduced motion (QA).

### Slop check (app/slop_check.md), fix round 1, on the final renders

Screens read: .site-verify/contact-sheet.jpg, desktop-light fold, mobile-light fold, desktop-light five-sets and explorer, desktop-dark mechanism (before the label fix), shots/tiles desktop and mobile sections 03, 05 and 06, qa/screenshots/phone-text-250.png and tablet-text-200.png (crops). Every tell re-scored.

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | The strip and the per-question explorer only make sense for this run's saved windows | none |
| T2 | 8 | Slate accent with ochre and blue series colours, the series colours only in keys, strips and charts | none |
| T3 | 10 | No gradients, glows or glass | none |
| T4 | 9 | One accent in the chrome | none |
| T5 | 9 | One focal point per fold | none |
| T6 | 8 | The question list is a run of bordered rows | none |
| T7 | 9 | Dealt centred hero, then left-aligned splits | none |
| T8 | 9 | Layout check no findings at 5 sizes; gate edge checks pass | none |
| T9 | 8 | 6 sizes on desktop, 2 weights, tabular figures | none |
| T10 | 10 | Lucide only | none |
| T11 | 9 | Radii 8, 12, 20, nested | none |
| T12 | 9 | No hype; each heading names its setting (the 480 now named where outcome (a) is stated) | heading and paragraph scope fixed this round |
| T13 | 9 | Targets 44 px; gate tap-size and collide pass | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Value labels clear of the zero line and grid after the fix; was 7 on the desktop "-17.8" label | fixed this round, re-scored on the tablet crop |
| T16 | 9 | Loading, Retry, error, empty, paged, disabled and success states (QA) | none |
| T17 | 9 | One entrance, one dealt moment, finite replay with pause | none |
| T18 | 9 | Contrast unchanged; both enlarged-text shots reflow without clipping | none |

Screen scores: desktop-light 8, mobile-light 8, desktop-dark 8. Worst three: T2, T6, T9 (as in round 3). Verdict: PASS (every tell 8 or more, no B tell under 8), after 1 fix round.

### Self-check judgement rows

Reading measure 68ch; type floor and tracking unchanged; hover only inside `(hover: hover) and (pointer: fine)`; UI states tested by QA; edge cases as in round 3. Every claim sits under a heading naming its setting: BANKING77 and CLINC150 under "The rerun on 180 questions", the three new sets and the descriptive 480 under "Amendment 1 on 300 new questions from three sets", the 99 and outcome (a) on 480 under the mechanism heading, both runs' checks under "Checks on the sealed run and the amendment". The paper half (Table 18 section, quote, figure) and our half (rerun, amendment, mechanism, explorer) are both present.

### Final lines (after the last site fix, in this order, 2026-12-15 02:40 to 02:45 IST)

    slop_scan.py website/src website/index.html: 2 signs (0 gating *): type 2
    verify.mjs --min-seo 60: [verify] PASS: 0 failures, 0 warnings
    taste gate (fix round 1 build, round 1): GATE: PASS
    toolkit QA: QA PASS: 42 passed, 0 failed

SEO is 66 by design (noindex until Harsh publishes); the floor is lowered to 60 and the finding is stated, not fixed. Amendment 2 had 1,640 of 1,980 calls at 02:30 IST and no result, so the page states it as running; a site round is needed once its claims exist.


## Amendment 2 build (2026-12-15, 04:25 to 05:05 IST)

Re-read for this round: $UI/app/slop_check.md and $UI/core/self-check.md. Changes (TASTE_REVIEW.md, "Amendment 2 build"): the hero lead and fact line, the statement note, a new #intervention section with a table and an interval chart, the methods evidence disclosure, and C5 and C20 reworded in data.json.

### Direction

Unchanged, except that the running label-swap test is now a finished result: the product is a local-backbone replication with a sealed within-question label-edit test whose result leads the page.

### The nine passes, on the changed parts

1. Spacing. #intervention uses the existing split, table and panel spacing; one screen at 1440 after the intro was cut, two on phones and tablets; layout check no findings at 5 sizes.
2. Color. No new tokens; the chart reuses the interval-chart classes.
3. Icons. None added.
4. Copy. Numbers are claims.json display values (`prt gate site` PASS). No "running", "no result yet", "wins by" or "predicts" on the page or in data.json. The insertion effect is stated as neither shown nor ruled out, matching reading (b). Humanizer rules (doc mode) applied by hand to the new sentences; slopscan on index.html is clean.
5. Type. No new sizes or weights.
6. Layout. One section added between the statement and the dark mechanism band, so the light, statement, light, dark rhythm holds.
7. Details. Both relabelling rows of the chart read "minus unedited" with the same sign convention (-16.6 and -4.2); value labels stay clear of the zero line.
8. Visuals. The new chart draws only results/analysis-a2-main.json values through data.json.
9. Motion. None added.

### Slop check, re-scored on the changed screens (shots/1440.png hero, statement and #intervention crops; shots/390.png #intervention crop)

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | The label-edit table and chart only make sense for this study's edits | none |
| T5 | 9 | One focal point per fold: the chart in #intervention | none |
| T8 | 9 | Layout and gate edge checks pass at 1440 and 390 | none |
| T12 | 9 | The heading names the setting ("one label edited inside a fixed prompt") and the reading | none |
| T15 | 9 | Signs consistent across the two relabelling rows after the fix; was 7 in the first draft (+16.6 beside -4.2) | fixed this round |

The other tells are unchanged from the fix round 1 scores (all 8 or more). Verdict: PASS (every tell 8 or more).

### Final lines (final build, 2026-12-15 05:01 to 05:06 IST, in this order)

    slop_scan.py website/src website/index.html: 2 signs (0 gating *): type 2
    verify.mjs --min-seo 60: [verify] PASS: 0 failures, 0 warnings
    taste gate (amendment 2 final build, round 1): GATE: PASS
    toolkit QA: QA PASS: 42 passed, 0 failed

## Fix round 1 resume build (2026-12-15, 05:35 to 06:20 IST)

Re-read for this round: $UI/app/slop_check.md (the T1 to T18 rows) and the taste GUIDE run and checklist (sections 4 and 5). Changes (TASTE_REVIEW.md, "Fix round 1 resume build"): the hero lead, the #intervention heading's grey half, the methods column heading and one methods sentence; copy only, no token, type, layout or motion change.

### Direction

Unchanged from the amendment 2 build.

### The nine passes, on the changed parts

1. Spacing. No change; the hero still ends on the fold at 390x844 (844 of 844) and 1024x768 (768 of 768) after the lead was shortened.
2. Color. No change.
3. Icons. No change.
4. Copy. "Barely helps" is gone from the page, data.json and claims.json; the insertion result reads "does not reliably help" and "not reliably", matching an interval of -0.2 to +5.1. The hero lead opens with its setting (99 held-out questions). Every number is a claims.json display value (`prt gate site` PASS). Humanizer rules (doc mode) applied by hand to the four changed strings; slopscan clean.
5. Type. No change.
6. Layout. No change.
7. Details. The methods heading now names amendment 1 and the released code, the two settings its paragraphs cover.
8. Visuals. No change.
9. Motion. No change.

### Slop check, re-scored on the changed screens (.site-verify desktop-light and mobile-light folds, desktop-dark and mobile-light #intervention shots)

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T5 | 9 | One focal point on the first screen: the h1, then the lead's bold effect; the saved example strip below | none |
| T12 | 9 | Headings and the lead name their setting and state the result without hype ("does not reliably help", "not reliably") | reworded this round |
| T13 | 9 | Hero ends on the fold at 390x844; layout check no findings at 5 sizes | lead shortened this round |
| T18 | 9 | QA declared-palette contrast and axe pass in both themes | none |

The other tells are unchanged from the earlier rounds (all 8 or more). Verdict: PASS (every tell 8 or more, no B tell under 8).

### Final lines (final build, 2026-12-15 05:49 to 05:58 IST, in this order)

    slop_scan.py website/src website/index.html: 2 signs (0 gating *): type 2
    verify.mjs --min-seo 60: [verify] PASS: 0 failures, 0 warnings
    taste gate (fix round 1 resume build, round 1): GATE: PASS
    toolkit QA: QA PASS: 42 passed, 0 failed
