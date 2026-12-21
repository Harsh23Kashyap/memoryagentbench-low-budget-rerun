# IDEAS

Written 2026-12-09. The three guiding questions: (1) when is an estimate reliable enough to act on, and when should a system fall back; (2) how to measure what a checker misses without the correct answers; (3) what decides which system answers a given question correctly.

## Candidates

1. **Low-budget winner on BANKING77, with intervals and a measured mechanism.** Rerun the paper's compute-matched low budget (about 4K tokens: tail-truncated long-context agent against BM25 top-1) with a local backbone, five sampled repeats at the released temperature 0.7, and a 95% interval clustered by question. Then count, for every question, how many examples carrying the gold label each agent actually sees, and test whether that count explains the winner. Questions 3 and 1. Cost: about 100 BM25 calls of 4K tokens per repeat; the long-context prefix is shared by all questions. Chosen.
2. **Cross-competency ranking reversal with intervals.** BM25 against long context on one Accurate Retrieval set and one Test-Time Learning set, bootstrap interval on each gap. Question 3. Rejected on cost: the shortest Accurate Retrieval context is 197K tokens, beyond a local 32K window, so the long-context arm would only measure truncation.
3. **What the SubEM checker credits on FactConsolidation.** The scorer keeps the best of the raw and parsed output, so an answer naming both the stale and the current fact counts as correct; count those cases without new labels. Question 2. Rejected as crowded: two later papers already dissect this split (arXiv 2610.36308, 2610.09193).
4. **Held-out replication on CLINC150.** The same low-budget comparison on a second Test-Time Learning set (151 labels, 100 questions) that the compute-matched table never used. Kept as a secondary measure if the time box allows.
5. **Label-free fallback rule.** Route each question to BM25 or long context by a signal available without the gold label (for example, whether the labels of the top BM25 neighbours agree). Question 1. Deferred: it needs candidate 1's per-question outcomes first.
6. **Repeat variance budget.** How much of a single Table 18 cell is sampling noise at temperature 0.7: the share of questions whose correctness changes between repeats. Folded into candidate 1 as a secondary measure.
7. **Chunk-size mismatch on Selective Forgetting.** The paper says 512 and the released configs use 4096. Rejected: it is a config discrepancy, not a research question, and the split is crowded (see 3).

## Novelty check

About 10 minutes on the arXiv API on 2026-12-09 (searches: "MemoryAgentBench" sorted by date, 20 results; BANKING77 with retrieval and in-context; test-time learning with memory agents; demonstration retrieval with many-shot). Closest work:

- Bertsch et al. 2024, "In-Context Learning with Long-Context Models: An In-Depth Exploration", https://arxiv.org/abs/2405.00200. Retrieval of demonstrations wins at short context and loses its edge with more demonstrations. Same shape as Table 18, but without the chunked memory-agent protocol, without the paper's budgets, and the abstract reports no per-question account of which examples were visible.
- Li et al. 2024, "Retrieval Augmented Generation or Long-Context LLMs? A Comprehensive Study and Hybrid Approach" (Self-Route), https://arxiv.org/abs/2407.16833. Per-query routing between RAG and long context by model self-reflection; not on MemoryAgentBench, not on classification.
- Agarwal et al. 2024, "Many-Shot In-Context Learning", https://arxiv.org/abs/2404.11018. Many-shot gains; no retrieval-budget comparison.
- arXiv 2610.36308, "When Retrieval Is Not Enough: Obsolete Facts in Agent Memory", and arXiv 2610.09193, "Bookkeeping, Composition, or Unreachable Gold? Reading MemoryAgentBench's Conflict-Resolution Scores Against a Frozen Last-Write Resolver". Both on the Selective Forgetting split only.
- arXiv 2610.30755, "Is Complex Agentic Memory Always Needed? Naive RAG Is Stronger Than We Thought". Compares memory systems on MemoryAgentBench among others; explains RAG wins by "higher coverage of necessary evidence", which is the general form of the label-support mechanism, measured on conversation tasks, not on Test-Time Learning.
- Statistical method: Miller 2024, "Adding Error Bars to Evals", https://arxiv.org/abs/2411.00640.

No paper found re-runs the Test-Time Learning compute-matched table, puts an interval on it, or counts gold-label support per question. Limits of this check: arXiv only, abstracts only, 10 minutes; Semantic Scholar citations and OpenReview comments were not searched.

## Chosen hypothesis

At the low budget (about 4K tokens), BM25 top-1 beats the tail-truncated long-context agent on BANKING77 because the retrieved chunk holds more examples whose label is the gold label (higher gold-label support), and not because retrieval adds anything once support is equal.

Mechanism: the long-context agent keeps the last 4,096 tokens of the memorized stream, about 220 examples spread evenly over 77 labels, so the gold label appears about three times. BM25 ranks chunks by word overlap with the question, and banking queries with the same intent share words, so the top chunk should over-represent the gold label. Both counts are fixed before any model call.

Outcomes that can be told apart:

- (a) Support explains the win: the paired gap (BM25 minus long context) is positive with a 95% interval above zero, BM25's gold-label support is higher on most questions, and within questions where the two agents' support falls in the same band the gap is inside the equivalence margin.
- (b) Retrieval adds something beyond support: the gap stays positive and outside the margin inside matched-support bands.
- (c) No reliable winner: the overall gap's 95% interval lies inside the margin (a tie) or spans zero and the margin (inconclusive). Then the paper's "significantly outperforms" does not carry over to this backbone and scale.
