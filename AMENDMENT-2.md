# AMENDMENT 2: a within-question intervention on the nearest example

## Status at sealing

Written 2026-12-15 before any model call for this amendment. PROTOCOL.md (sealed 2026-12-09) and AMENDMENT-1.md (sealed 2026-12-14) and their results stay as reported. This amendment adds a third, separately sealed test; it changes no earlier verdict.

## Why

Amendment 1 found that on the 99 held-out discordant questions (NLU, TREC Coarse, TREC Fine; only one agent's visible context holds a gold-label nearest example) the agent with that example scores 12.5 points higher on average, 95% interval 4.2 to 20.6. That is an association between two separately built contexts that differ in thousands of tokens. It does not show that the nearest example causes the answer. This amendment edits one example label inside a fixed prompt and measures what the same backbone does.

## Cohort

The same 99 questions: every question 0 to 99 of NLU, TREC Coarse and TREC Fine whose low-budget nearest-example match differs between the arms (results/prepared/nlu.json, trec_coarse.json, trec_fine.json, field low.nn_match_*). 24 NLU, 35 TREC Coarse, 40 TREC Fine; the BM25 context holds the match for 63 and the long-context window for 36. Outputs for these questions on the unedited prompts already exist (amendment 1 main run); no edited prompt has been sent to any model.

TREC Coarse and TREC Fine use the same 100 question texts (100 of 100 question sha256 values shared, results/reanalysis-r1.json scope). Their contexts and label sets differ, so they are kept as two strata, and this is stated beside every pooled result.

## Intervention

scripts/prepare_a2.py rebuilds both arms' unedited prompts with the sealed code (each sha256 equals the amendment 1 run's prompt sha256, checked), then makes four edits per question. Each edit changes only the label digits of one visible example, in place; no example is moved, added or deleted. M is the arm whose visible context holds the gold-label nearest example, U the other arm, g the gold label, u the label of U's nearest example.

- near_remove (on M): the nearest example's label g becomes the decoy d.
- far_remove (on M, control): the most distant other example labelled g becomes d.
- near_insert (on U): the nearest example's label u becomes g.
- far_insert (on U, control): the most distant other example whose label is wrong and has as many digits as u becomes g.

d is u when it has as many digits as g (71 of 99), otherwise the most frequent wrong label of g's length in M's visible examples, smallest number on ties (28 of 99). Most distant: lowest word-set Jaccard with the question, ties to the example closest in position to the nearest one, then the earliest. Near and far edits of the same kind change the prompt by the same characters: 0 characters for both removal edits on all 99, and for the insertion edits 0 on 71, minus 1 on 20 and plus 1 on 8, identical between near and far. The o200k token count is unchanged by every edit. All four edits are available for all 99 questions (results/prepared/a2-edits.json); M holds at least 4 gold-label examples in every case (mean 18.5), so the removal edits never remove the last gold-label example. After each edit the nearest-example match is the expected one (checked in prepare_a2.py).

Backbone and settings are amendment 1's: qwen2.5:7b-instruct-q4_K_M on the shared Ollama 0.32.1 server at 127.0.0.1:11434 (digest prefix 845dbda0ea48), num_ctx 8192, keep_alive 5 minutes, temperature 0.7, num_predict 20, seed 1000 x (repeat + 1) + question index, 5 repeats, lenient parse. 99 x 4 x 5 = 1,980 calls. The unedited condition is not rerun: its 5 outputs per question come from the amendment 1 main run with the same prompts and seeds (that run's clean rerun matched 2,999 of 3,000 outputs).

## Primary endpoints

Unit: the question; accuracy is the mean over its 5 repeats.

- Removal effect R: accuracy on far_remove minus accuracy on near_remove, on M, mean over the 99 questions.
- Insertion effect I: accuracy on near_insert minus accuracy on far_insert, on U, mean over the 99 questions.

Each contrast holds the prompt length and the kind of edit fixed and differs only in which example is edited, so it isolates the nearest example's role from the effect of changing any label.

Interval: percentile bootstrap over questions within the 3 dataset strata, 10,000 resamples, resampling stream 20261209 (scripts/analyze_a2.py). A context-clustered interval (resample the 3 contexts, then questions) is reported beside it; with 3 contexts it is coarse.

## Reading, fixed before any output

- (a) R and I both have intervals above zero: the nearest example drives the answer for this backbone, in both directions.
- (b) Exactly one of them above zero: the effect is one-directional (removal only or insertion only); reported as such.
- (c) Both intervals inside plus or minus 5 points: editing the nearest example does not change the answer more than editing a distant one, so the amendment 1 association is not causal for this backbone.
- (d) Anything else: inconclusive.

## Secondary measures

- Totals against the unedited outputs: accuracy on M unedited minus near_remove, and near_insert minus U unedited; far edits against unedited (expected near zero).
- Decoy copying: share of near_remove outputs that are exactly d minus the same share on far_remove; share of near_insert outputs that keep u minus the same on far_insert.
- R and I split by which arm holds the match (BM25 63, long context 36) and by dataset, each with its own interval.
- Call errors, parse rate, the largest prompt token count reported by the server.

## Size

Planning standard deviation of a per-question contrast: 0.42, the observed standard deviation of the per-question aligned gap on these 99 questions. At 99 questions the standard error is about 4.2 points, the 95% half-width about 8.3 points and the minimum detectable effect at 80% power about 11.8 points. Outcome (c) needs both intervals inside plus or minus 5 points, which this size reaches only if the contrasts vary much less than 0.42 across questions; a null result is more likely to read (d) than (c), and that is stated here.

## Screen

Before the main run, the same four edits on the 6 discordant BANKING77 development questions (0 to 19, already used in development, results/exposure-ledger.md), 1 repeat, 24 calls into results/dev/a2-screen (results/prepared/a2-screen-edits.json). The screen passes with 0 call errors, a parse rate of at least 90% and every prompt under 8,192 server tokens (scripts/screen_check_a2.py). Its accuracies are not read before the main run ends and are not part of any endpoint. If the screen fails, the main run does not start and the failure is reported.

## Run, validation, rerun

- Sequence: `sh scripts/run_sealed_a2.sh` (screen, screen check, main run into results/runs/a2-main, then results/analysis-a2-main.json), each model step through `PRT_SHARED_MODEL=1 PRT_HEAVY_GB=6 python3 -m prt heavy`.
- Second implementation: a validator that imports no package code rebuilds the edits from the parquet and the sealed prepared inputs, re-reads progress and receipts, recomputes R, I and the secondaries, and must reject a list of planted corruptions.
- Clean rerun: a fresh venv from the same uv.lock outside environment/, deleted after, repeating every call with the same seeds into results/runs/a2-rerun. Tolerance as in PROTOCOL.md: each condition's mean accuracy within 2 points, R and I within 2 points, verdict unchanged.

## Failure handling

- A call error is kept with its text and excluded from that question's mean; above 2% call errors the run is reported as failed and a new run directory and AMENDMENT-3.md are required. A parse rate under 90% is a format failure.
- The run is resumable: after a crash or a stop (3 consecutive connection failures), `sh scripts/run_sealed_a2.sh --resume` continues the same directory. Calls with a successful record are skipped; nothing in progress.jsonl or receipts/ is rewritten; a receipt left without a progress record is kept and the new one gets a .retryN name. Analysis uses the first successful record of each call.
- The shared server is never started, stopped or restarted by this package. If it is unavailable, the step waits or is recorded as unrun with its command.
- If the seal check fails the runner stops.

## Sealed files

This amendment, scripts/prepare_a2.py, scripts/run_a2.py, scripts/run_sealed_a2.sh, scripts/screen_check_a2.py, scripts/analyze_a2.py, results/prepared/a2-edits.json and results/prepared/a2-screen-edits.json, in results/freeze-a2.json. Each edited prompt in results/prepared/a2-prompts/ is checked against its sha256 in the sealed edits files before it is sent. results/freeze.json and results/freeze-a1.json are unchanged and all three are checked before every call.
