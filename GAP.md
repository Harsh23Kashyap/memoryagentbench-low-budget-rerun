# GAP: MemoryAgentBench (Hu, Wang, McAuley, ICLR 2026, arXiv 2507.05257v4)

Written 2026-12-09.

## Demonstrated

- The paper scores long-context agents, RAG agents and agentic memory agents on four competencies (Accurate Retrieval, Test-Time Learning, Long-Range Understanding, Selective Forgetting) with 2,071 questions fed chunk by chunk. Abstract: "Empirical results reveal that current methods fall short of mastering all four competencies".
- Section 5.2 names the per-competency winners: "(1) Superiority of RAG methods in Accurate Retrieval Tasks" and "(2) Superiority of Long-Context Models in Test-Time Learning and Long-Range Understanding." Table 3: BM25 with GPT-4o-mini averages 60.5 on Accurate Retrieval against 49.2 for the GPT-4o-mini long-context agent; on Test-Time Learning the order flips, 44.5 against 48.6.
- Appendix "Strict Compute-Matched Comparative Experiments" (Table 18, GPT-4.1-mini, BANKING77, 100 questions): at a budget of about 4K tokens BM25 top-1 scores 83.0 and the truncated long-context agent 74.0; at about 40K (top-10) 89.0 against 90.0; at about 104K 88.0 against 93.0. The text calls the low-budget gap significant: "At the Low (~4K) budget, RAG (83.0) significantly outperforms LC models (74.0)".
- Assumptions: one closed backbone per cell, sampling at temperature 0.7 in the released configs (Long_context_agent_gpt-4o-mini.yaml, Simple_rag_gpt-4o-mini-bm25.yaml), one run per cell, exact-match scoring on the first output line for the classification sets.

## Reproducible here

- Released per-example outputs: none (the repository has no outputs folder; the Hugging Face dataset at revision 7ea066982b140a19337e17e60d45d4076e042faf holds inputs only). Exact re-scoring of the paper's runs is therefore impossible.
- What this laptop can run: the benchmark's own long-context agent and BM25 agent logic (MIT code: sentence chunker, memorize and query templates, tail truncation, BM25 retrieval, exact-match scorer) with a local open-weight backbone through Ollama. The BANKING77 context is 404,907 characters, 106,278 o200k tokens (the paper's dataset overview table, Section 3, lists 103K; the counting rule behind 103K is not stated), 5,897 labelled examples over 77 numeric labels, 100 questions.
- Budgets this laptop can hold: the low budget (about 4K tokens per call) at the paper's own setting, and a medium budget capped by the local model's 32,768-token native window rather than the paper's 40K. The high budget (full 106K context for every one of 100 BM25 calls) is out of reach in the time box.
- The numbers will not match Table 18 in level, because the backbone differs (a 7B local model against GPT-4.1-mini). What can be compared is the ordering and the size of the gap.

## Weakness

- Every cell in Table 18 is one run of 100 questions at temperature 0.7, with no interval. A 9-point gap on 100 paired binary outcomes can sit inside sampling noise once repeat-to-repeat variation is added, so "significantly outperforms" is not tested in the paper.
- The paper explains the low-budget win by mechanism ("precise retrieval of relevant examples, while LC models suffer heavily from truncation") but never measures it. Which examples each agent actually sees is fully determined before the model runs, so the claimed mechanism can be checked per question.
- The released code records the retrieved chunks to disk but the paper reports no per-question analysis of what decided the winner.

## Prior work

- Long context against RAG in general: Xu et al. 2023 (arXiv 2310.03025), Li et al. 2024 with Self-Route per-query routing (arXiv 2407.16833), Yu et al. 2024 (arXiv 2409.01666), Li et al. 2024 (arXiv 2501.01880). None of them uses MemoryAgentBench or the compute-matched budgets.
- Demonstration retrieval against long-context in-context learning: Bertsch et al. 2024 (arXiv 2405.00200) report that "example retrieval shows excellent performance at low context lengths but has diminished gains with more demonstrations", on BANKING77 among others, without the chunked memory-agent protocol. This is the closest prior result and predicts the same shape as Table 18.
- Later work on MemoryAgentBench found in a 10-minute arXiv search (2026-12-09): several papers re-examine the Selective Forgetting split (arXiv 2610.36308, 2610.09193) or compare memory systems (arXiv 2610.30755, 2608.12888). None found re-runs the Test-Time Learning compute-matched table, adds intervals to it, or measures the label-support mechanism.
- Interval method: Miller 2024 (arXiv 2411.00640) recommends clustered standard errors and paired differences for evaluations with repeated samples; the study follows that.

## Outcomes

- Useful: the low-budget BM25 advantage on BANKING77 has a 95% interval that excludes zero across repeats, and gold-label support in the visible context accounts for most of it (the per-question gap shrinks inside matched-support strata), or it does not, which says something else decides.
- Tie: the paired difference sits inside a stated equivalence margin, which means the paper's "significantly" does not hold at this scale with this backbone.
- Inconclusive: the 95% interval spans both the margin and zero; the cohort was too small, and the study reports that rather than a direction.
- Failure: the local backbone cannot follow the "label: N" format (accuracy near the zero-shot 0.6 reported in Table 16 for both agents), so the comparison carries no information.
