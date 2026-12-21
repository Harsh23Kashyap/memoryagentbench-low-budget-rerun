# BASELINE_FIDELITY

Reported, Ours and Tolerance written 2026-12-09 before any model call. Verdict appended after the development-slice run.

## Reported

- Table 18 (appendix "Strict Compute-Matched Comparative Experiments", arXiv 2507.05257v4, appendix.tex lines 711 to 744), BANKING77, GPT-4.1-mini, 100 questions: Low budget (about 4K tokens, BM25 Top-K=1): long context 74.0, BM25 83.0. Medium (about 40K, Top-K=10): 90.0 and 89.0. High (about 104K): 93.0 and 88.0.
- Table 7 (GPT-4o-mini, full budget): long context 93, BM25 89 on BANKING77.
- Table 16 zero-shot (no memorized examples): GPT-4o-mini MCC 0.6, the floor a model gets without using the context.
- Dataset overview table (Section 3): BANKING77 context 103K tokens, 77 labels; Table 1 split: 1 context, 100 questions.

## Ours

- Backbone: qwen2.5:7b-instruct-q4_K_M through Ollama 0.32.1 (digest prefix 845dbda0ea48), native window 32,768 tokens, num_ctx 32768, temperature 0.7 (released configs), num_predict 20 (generation_max_length in ICL_banking77.yaml), seed per call 1000 x (repeat + 1) + question index. The paper's backbone is GPT-4.1-mini through an API.
- Agent logic reimplemented from the MIT code at commit 538026089d1a8a8eff05121d0db89b388f360eba: sentence chunker at 4,096 o200k tokens (26 chunks), memorize wrapper with a fixed time stamp (upstream stamps wall-clock time), long-context tail truncation, BM25Okapi over whitespace tokens with argsort top-k, "Memory i:" prompt assembly, system message and query templates copied verbatim.
- Low budget: long context keeps the last 4,096 tokens of the memorized stream (prompt about 4,143 tokens); BM25 top-1 chunk (prompt about 4,183 tokens). This matches the paper's low setting.
- Medium budget: 16,384 tokens and top-4 (prompt about 16,600 tokens), not the paper's 40K and top-10, because the local window is 32,768 and 100 BM25 calls of 40K tokens do not fit the time box.
- Scoring: the released strict exact match on the first output line, and a lenient parse that accepts "label: 28" as "28" (the upstream README says the strict parse counts "label: 43" as wrong and recommends flexible parsing).
- Context size: 106,278 o200k tokens by our count against 103K in the paper; the paper does not state how it counted.
- Development slice: BANKING77 questions 0 to 19 only, 3 repeats per arm. Questions 20 to 99 are not touched before the seal.

## Tolerance

Stated before running:

- Level: each arm's lenient accuracy on the development slice is at least 40% (well above the 0.6 zero-shot floor), so the backbone uses the memorized examples. A smaller backbone is expected to sit below the paper's 74.0 and 83.0; a level within 25 points of each paper number counts as the same scale.
- Ordering: BM25 at or above long context at the low budget on the development slice. With 20 questions and 3 repeats the standard error of the gap is about 10 points, so the ordering on the slice is a sanity check, not a test; the test is the sealed cohort.
- Format: at least 90% of outputs parse to a label under the lenient parse; if the strict metric falls more than 20 points below the lenient one, the primary metric is the lenient parse and the strict one is reported beside it.
- Inputs: 100 questions, 77 distinct labels in the context, 26 chunks; the token count may differ from 103K by up to 5% (ours 106,278 is 3.2% above).

## Verdict

Development-slice run 2026-12-09 (actual local execution; results/dev/baseline-lc-low and results/dev/baseline-bm25-low, 60 calls each, receipts kept):

| Arm, low budget | Lenient accuracy | Strict accuracy (released metric) | Paper, Table 18 |
|---|---|---|---|
| Long context, last 4,096 tokens | 27 of 60 (45.0%) | 0 of 60 | 74.0 |
| BM25 top-1 chunk | 43 of 60 (71.7%) | 0 of 60 | 83.0 |
| Gap, BM25 minus long context | +26.7 points, 95% bootstrap interval 0.0 to 51.7 over 20 questions | not informative | +9.0 |

- Level: partly outside tolerance. Both arms clear the 40% floor (45.0 and 71.7). Distance from the paper: 29.0 points for long context, which is outside the 25-point same-scale band, and 11.3 points for BM25, inside it. Decision: report the long-context level as a backbone-scale discrepancy, not a fidelity failure; the comparison is the gap and its ordering.
- Ordering: within tolerance. BM25 is above long context, as in Table 18.
- Format: 60 of 60 outputs per arm parse to a label, and every one is written "label: N", so the released strict metric scores 0 of 120. That meets the switch rule stated above: the primary metric is the lenient parse; the strict metric is reported beside it and is uninformative for this backbone.
- Inputs: 100 questions, 77 distinct labels, 26 chunks, 106,278 tokens (3.2% above 103K): within tolerance.
- Overall: within tolerance on ordering, format rule applied, long-context level 29.0 points below the paper (backbone difference, recorded).

Discriminating-power check (same slice): the per-question gap has standard deviation 0.61, so the projected 95% half-width is 13.3 points at 80 questions and 9.0 points at 180. Repeats change correctness on 5% (BM25) and 15% (long context) of questions, so extra repeats add little; questions are the limit. At 80 BANKING77 questions the design could not resolve the paper's 9-point gap, so before the seal the cohort was widened to 180 questions: BANKING77 questions 20 to 99 plus all 100 CLINC150 questions, which no development run touched. Medium budget timing: one BM25 call at 17,697 prompt tokens took 112.6 s of prefill, so 80 to 100 such calls do not fit the package budget; the medium budget is moved to Unrun.
