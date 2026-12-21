# PROTOCOL: does the low-budget BM25 win on Test-Time Learning hold, and what decides it per question

## Status at registration

UNRUN; locally frozen. Registered 2026-12-09 before any sealed run. Development runs used BANKING77 questions 0 to 19 only (results/exposure-ledger.md). No model output exists for the evaluation cohort.

## Question

MemoryAgentBench Table 18 reports that at a budget of about 4K tokens BM25 top-1 retrieval beats a tail-truncated long-context agent on BANKING77, 83.0 against 74.0, from one sampled run of 100 questions, and calls the gap significant without an interval. Two questions: is the gap reliably above zero once questions and repeated samples are accounted for, and what property of the visible context decides which agent answers a given question correctly? (Guiding question 3, with question 1 as the reading: when is a single benchmark cell reliable enough to pick a system.)

## Hypothesis

H1 (direction): at the low budget, BM25 top-1 accuracy minus long-context accuracy is above zero.

H2 (mechanism): the gap is carried by whether the agent's visible context contains a close neighbour of the question that carries the gold label (nearest-example match, word-set Jaccard), not by how many gold-label examples it holds. Deterministic counts fixed before any model call: on BANKING77 the two agents see the same number of gold-label examples (2.88 against 2.98 on average) but the nearest visible example carries the gold label for 39% of questions under BM25 and 29% under long context.

Outcomes that can be told apart:

- (a) H1 and H2: primary interval above zero; the gap on nearest-example-concordant questions lies inside the equivalence margin; on discordant questions the agent with the match wins (aligned gap interval above zero).
- (b) H1 without H2: primary interval above zero and the concordant gap's interval above the margin.
- (c) No reliable winner: the primary interval lies inside the margin (tie) or spans zero (inconclusive).

## Data

Test_Time_Learning parquet from Hugging Face ai-hyz/MemoryAgentBench, revision 7ea066982b140a19337e17e60d45d4076e042faf, sha256 5338753be48f925d03318eed66117286e3489025fabe050a547bd086cd7d79c0. Rows icl_banking77_5900shot_balance (5,897 examples, 77 labels, 106,278 o200k tokens, 100 questions) and icl_clinic150_7050shot_balance (151 labels, 104,972 tokens, 100 questions). Deterministic per-question inputs in results/prepared/banking77.json and results/prepared/clinc150.json (sealed).

## Evaluation cohort

Fixed now: BANKING77 questions 20 to 99 (80) and CLINC150 questions 0 to 99 (100), 180 questions. Development slice, excluded: BANKING77 questions 0 to 19. CLINC150 is held out from development entirely; Table 18 never used it. The cohort was widened from 80 to 180 before the seal because the development slice showed 80 questions cannot resolve a 9-point gap (BASELINE_FIDELITY.md, discriminating-power check).

## Methods

- Backbone qwen2.5:7b-instruct-q4_K_M through Ollama 0.32.1 at 127.0.0.1, digest prefix 845dbda0ea48, num_ctx 32768, temperature 0.7, num_predict 20, seed 1000 x (repeat + 1) + question index, 5 repeats per question and arm.
- Both arms reimplement the MemoryAgentBench code at commit 538026089d1a8a8eff05121d0db89b388f360eba (src/mab_ttl.py): chunks of at most 4,096 o200k tokens from the NLTK sentence splitter, each wrapped in the in_context_learning memorize template with a fixed time stamp, the upstream system message and query templates.
- Long-context arm (low budget): the memorized stream truncated to its last 4,096 tokens, then the question.
- BM25 arm (low budget): BM25Okapi over whitespace tokens of the wrapped chunks, query is the whole query message (the in_context_learning template has no "Now Answer the Question:" marker, so upstream uses the whole message), top-1 chunk shown as "Memory 1:".
- Runners: scripts/run_arm.py (checks the seal, refuses an existing output directory, one gzip receipt per call, JSONL progress), scripts/run_sealed.sh (the exact sequence), scripts/analyze.py.

## Control

The long-context arm at the same budget: same backbone, same prompts, same sampling, prompt length within 3% (cohort means 4,143 against 4,182 tokens on BANKING77 and 4,139 against 4,036 on CLINC150), and the same memorized stream. It is the paper's own comparison and the strongest equally informed alternative at this budget.

## Primary endpoint

Pooled paired gap: for each question, BM25 accuracy over its 5 repeats minus long-context accuracy over its 5 repeats, lenient label parse; mean over the 180 questions. Numerical target from the paper: +9.0 points (Table 18). Decision: interval above zero supports H1; inside plus or minus 5 points is a tie; anything else crossing zero is inconclusive.

## Analysis plan

- Independent unit: the question. Repeats are nested in questions and averaged first.
- Clustering and interval: percentile bootstrap over questions, resampled within dataset strata, 10,000 resamples, generator seed 20261209 (scripts/analyze.py).
- Size: development standard deviation of the per-question gap 0.61; at 180 questions the standard error is about 4.5 points, the 95% half-width about 8.9 points and the minimum detectable gap at 80% power about 12.7 points. A true gap of 9 points has roughly 50% power; this is stated, not hidden, and an inconclusive result is a valid outcome.
- Mechanism (H2): split questions by whether the nearest-example match agrees between arms (results/prepared, field nn_match). Concordant gap: mean paired gap on concordant questions, with interval, compared with the 5-point margin. Aligned gap on discordant questions: accuracy of the arm whose visible context has the match minus the other, with interval. Discordant-pair floor: at least 30 discordant questions pooled (prepared inputs give 34 of the 80 BANKING77 cohort questions and 35 of the 100 CLINC150 questions, 69 in total); below 30 the mechanism test is reported as underpowered.
- Equivalence margin: 5 points.
- Inconclusive: an interval that spans zero and leaves the margin.
- Metric: lenient parse (first line, "label: N" or "N"); the released strict exact match is reported beside it.

## Secondary measures

- Per-dataset gap with interval (BANKING77 against CLINC150). Prediction from the deterministic inputs: the BANKING77 gap exceeds the CLINC150 gap, because the nearest-example match difference is 10 points on BANKING77 and 1 point on CLINC150.
- Strict exact-match accuracy per arm.
- Repeat flip share: the fraction of questions whose correctness changes across the 5 repeats, per arm.
- Gold-label support and nearest-example match rates per arm.
- Call errors per arm.

## Costs

Measured on development runs: about 8 s per BM25 question at the low budget with prefix reuse, about 26 s for an uncached 4.5K-token prefill, 0.03 s prefill for a repeated prompt. Estimate for 1,800 calls: about 30 minutes, plus the same for the clean rerun. No paid API, no network beyond 127.0.0.1 during runs.

## Rerun tolerance

The clean rerun (`sh scripts/run_sealed.sh rerun`) repeats every call with the same seeds. Tolerance: each arm's pooled accuracy within 2 points of the first run, the primary gap within 2 points, and the primary verdict unchanged. Outside that, both runs are reported and the verdict is marked unstable.

## Failure handling

- A call error is kept as a record with error text and excluded from that question's mean; if more than 2% of calls in an arm fail, the run is reported as failed and a new run directory with an AMENDMENT-1.md is required.
- A crash leaves the run directory without done.json; it is kept and a new directory is used. No directory is ever overwritten or deleted.
- If the seal check fails the runner stops; any change to a sealed file needs an amendment and a new seal file name.
- If outputs stop parsing (under 90% parse rate), the run is reported as a format failure.

## Validation scope

Validated: the scorer, parser, nearest-example parser, tail truncation, BM25 ordering, prompt assembly, seed uniqueness and runner refusals (tests/test_pipeline.py, 12 tests). Not validated: equality with the upstream Python pipeline call by call (the upstream code needs OpenAI keys and langchain; it was read, not executed), and the langchain_community BM25Retriever internals (FEASIBILITY.md).

## Unrun

- Medium budget, both arms: `python3 -m prt heavy -- environment/.venv/bin/python scripts/run_arm.py --dataset banking77 --arm bm25 --budget med --qi 20-99 --repeats 5 --out main-banking77-bm25-med` and the same with `--arm lc`. Measured cost about 100 s per BM25 question; does not fit the package budget.
- High budget (full context): needs a model window above 106K tokens.
- The other three Test-Time Learning sets (NLU, TREC Coarse, TREC Fine), other backbones, and the paper's GPT-4.1-mini.
- A label-free routing rule between the two agents (IDEAS.md candidate 5).
