# Exposure ledger

Every look at model outputs or outcome-related inputs before the seal.

| When (2026-12-09, +0530) | What | Questions | Seen | Effect on design |
|---|---|---|---|---|
| before any model call | scripts/prepare.py on BANKING77 and CLINC150: chunks, budgets, BM25 picks, gold-label support, nearest-example label match | all 100 of each set (inputs and gold labels only, no model outputs) | support is equal across arms (BANKING77 low: 2.88 vs 2.98 gold examples); nearest-example match differs (39% vs 29%) | hypothesis changed from label count to nearest-example match before any run |
| 00:55 | results/dev/baseline-bm25-low, 3 repeats | BANKING77 0 to 19 | accuracy and outputs | baseline verdict |
| 00:57 | results/dev/baseline-lc-low, 3 repeats | BANKING77 0 to 19 | accuracy and outputs | baseline verdict; lenient metric chosen (all outputs are "label: N") |
| 01:00 | results/dev/timing-bm25-med, stopped after 2 calls (no done.json) | BANKING77 0 | prefill time 112.6 s, 1 wrong answer | medium budget moved to Unrun |
| 01:05 | results/dev/analysis-dev-baseline*.json | BANKING77 0 to 19 | gap +26.7, nearest-example split 14 concordant, 6 discordant | cohort widened to 180 questions |

Not exposed before the seal: model outputs for BANKING77 questions 20 to 99 and for all CLINC150 questions.

## Amendment 1 (2026-12-14, +0530)

| When | What | Questions | Seen | Effect on design |
|---|---|---|---|---|
| 07:10, before the amendment seal | scripts/prepare_a1.py on NLU, TREC Coarse and TREC Fine: chunks, BM25 picks, gold-label support, nearest-example flags, prompt-token means | all 100 of each set (inputs and gold labels only, no model outputs) | discordant counts 24, 35 and 40; support about 5 gold-label examples per window, about 43 on TREC Coarse | none; counts written into AMENDMENT-1.md |
| 07:09 to 07:13, run started before the seal, result read after it | results/dev/ctx8192-lc-low and ctx8192-bm25-low, BANKING77 0 to 19, 3 repeats, num_ctx 8192 | the development slice only | 120 of 120 outputs identical to the num_ctx 32768 development runs (results/a1-window-check.json) | selects A1-pooled as primary under the rule fixed in AMENDMENT-1.md before the result was read |

Not exposed before the amendment seal (07:11:47): any model output for NLU, TREC Coarse or TREC Fine.

## Amendment 2 (2026-12-15, +0530)

| When | What | Questions | Seen | Effect on design |
|---|---|---|---|---|
| before the amendment seal | amendment 1 outputs on the unedited prompts, and scripts/reanalysis_r1.py (results/reanalysis-r1.json) | the 99 held-out discordant questions and the rest of the 480 | the unedited accuracies, the 12.5 aligned gap and its BM25-only and long-context-only rows; TREC Coarse and TREC Fine share all 100 question texts | the planning standard deviation 0.42 and the stratum note in AMENDMENT-2.md |
| before the amendment seal | scripts/prepare_a2.py: edited prompts and edit metadata, no model calls | the 99 questions and 6 BANKING77 development questions | edit availability 99 of 99 per condition, decoy rule counts 71 and 28, character and token deltas | counts written into AMENDMENT-2.md |
| after the seal (00:11:34), from 00:11:42 | results/dev/a2-screen, 24 calls, 1 repeat | BANKING77 development questions 0 to 19 that are discordant (6) | the screen rule only (errors, parse rate, prompt length); accuracies not read before the main run ends | decides whether the main run starts |

Not exposed before the amendment seal: any model output on an edited prompt.
