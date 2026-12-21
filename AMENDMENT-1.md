# AMENDMENT 1: three more Test-Time Learning sets for the inconclusive primary

## Status at sealing

Written 2026-12-14 before any model output exists for the amendment cohort. The original protocol (PROTOCOL.md, sealed 2026-12-09T01:05:57+0530) and its result stay as reported: the 180-question primary gap is +7.4 points, 95% interval -0.6 to +15.6, inconclusive. This amendment does not replace that verdict; it adds a second, separately sealed test.

## Why

The original design had about 50% power for a true 9-point gap (PROTOCOL.md, Analysis plan), and the primary came out inconclusive. The observed standard deviation of the per-question gap on the 180 sealed questions is 0.55. Two Test-Time Learning sets cannot give more questions: BANKING77 and CLINC150 hold 200, and 20 went to development. The other three Test-Time Learning sets in the same released parquet (NLU, TREC Coarse, TREC Fine, 100 questions each) were never opened in development and no model has seen them in this study.

## What changes

1. Cohort: add NLU (icl_nlu_8296shot_balance), TREC Coarse (icl_trec_coarse_6600shot_balance) and TREC Fine (icl_trec_fine_6400shot_balance), questions 0 to 99 of each, 300 questions. Same parquet, same revision and sha256 as PROTOCOL.md.
2. Inputs: results/prepared/nlu.json, trec_coarse.json and trec_fine.json from scripts/prepare_a1.py, which calls the sealed scripts/prepare.py logic unchanged. Context sizes 106,162, 105,556 and 102,937 o200k tokens; 27, 26 and 26 chunks.
3. Context window: the study now runs against the shared Ollama server (0.32.1, same model digest prefix 845dbda0ea48), whose context cap is 8,192 tokens. scripts/run_arm_a1.py requests num_ctx 8192 instead of 32768 and keep_alive 5 minutes instead of 60. The longest amendment prompt is 4,202 o200k tokens, so nothing is truncated. Everything else (templates, chunking, BM25, seeds 1000 x (repeat + 1) + question index, temperature 0.7, num_predict 20, 5 repeats, lenient parse) is the sealed code.
4. Window check, rule fixed here before its result is read: the 120 development calls (BANKING77 questions 0 to 19, both arms, 3 repeats) are repeated at num_ctx 8192 into results/dev/ctx8192-lc-low and ctx8192-bm25-low and compared output by output with results/dev/baseline-lc-low and baseline-bm25-low (num_ctx 32768). If all 120 outputs are identical, the amended primary pools all 480 questions. If any output differs, the amended primary uses the 300 new questions only and the 480-question pool is reported as a secondary.

## Amended primary endpoint (A1)

Pooled paired gap, BM25 top-1 accuracy minus long-context tail accuracy, lenient parse, low budget, mean over questions of each question's 5-repeat accuracy:

- A1-pooled: 480 questions in 5 dataset strata (the 180 sealed main-run questions and the 300 new ones), if the window check passes.
- A1-new: the 300 new questions in 3 strata; primary if the window check fails, secondary otherwise.

Interval and decision are the sealed ones: percentile bootstrap over questions within dataset strata, 10,000 resamples, generator seed 20261209 (scripts/analyze.py, unchanged); interval above zero supports H1, inside plus or minus 5 points is a tie, anything else crossing zero is inconclusive. Paper target for direction: +9.0 points (Table 18, BANKING77 only).

Size, from the observed standard deviation 0.55: at 480 questions the standard error is about 2.5 points, the 95% half-width about 4.9 points and the minimum detectable gap at 80% power about 7.0 points; at 300 questions about 3.2, 6.2 and 8.9 points. Questions within a set share one memorized context, so the interval covers question sampling, not context sampling.

## Secondary measures

- Per-dataset gap with interval for each new set, and A1-new or A1-pooled, whichever is not primary.
- Mechanism on the new sets and pooled: concordant gap against the 5-point margin and the aligned gap on discordant questions (deterministic counts before any output: 24 of 100 NLU, 35 of 100 TREC Coarse and 40 of 100 TREC Fine questions are discordant, 99 in total).
- No prediction is made for which new set has the larger gap. Gold-label support is far higher on TREC Coarse (about 43 gold-label examples per context, 6 labels) than elsewhere (about 5).
- Strict exact match, repeat flip share, call errors per arm.

## Run, validation, rerun

- Main: `sh scripts/run_sealed_a1.sh main-a1` (6 arms, 3,000 calls, then results/analysis-main-a1-new.json and results/analysis-main-a1-pooled.json).
- Second implementation: a validator that imports no package code re-reads the raw progress files, receipts, prompts and prepared inputs for all five sets, recomputes A1, and must reject a list of planted corruptions.
- Clean rerun: a fresh venv (environment/.venv-a1rerun from the same uv.lock, no cache), an empty tokenizer cache and env -i, `sh scripts/rerun_clean_a1.sh`. Tolerance as in PROTOCOL.md: each arm within 2 points, gap within 2 points, verdict unchanged.

## Failure handling

As in PROTOCOL.md. If the shared server is unavailable or a run waits more than 20 minutes for admission, the step is recorded as unrun with its command; no partial arm is ever analysed as complete.

## Sealed files

This amendment, scripts/run_arm_a1.py, scripts/prepare_a1.py, scripts/run_sealed_a1.sh, scripts/rerun_clean_a1.sh and the three new prepared inputs, in results/freeze-a1.json. The original results/freeze.json is unchanged and both are checked before every amendment call.
