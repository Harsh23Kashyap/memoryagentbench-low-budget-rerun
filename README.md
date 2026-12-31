# MemoryAgentBench low-budget comparison: a local-backbone replication with intervals

[Open the website](https://harsh-memoryagentbench-replay.dhruv249983.chatgpt.site) · [Browse the source](https://github.com/Harsh23Kashyap/memoryagentbench-low-budget-rerun)

**Project guide:** [Results and limitations](FINDINGS.md) · [Study plan](PROTOCOL.md) · [Website setup](website/README.md) · [Release notes](SOURCE_RELEASE_NOTES.md)

This repository reruns one comparison from "Evaluating Memory in LLM Agents via Incremental Multi-Turn Interactions" (MemoryAgentBench, ICLR 2026, arXiv 2507.05257) on a local 7B model, adding repeats, bootstrap intervals, three more Test-Time Learning sets, a per-question look at which agent scores higher, and a test that edits one example's label inside a fixed prompt.

## What kind of study this is

A local-backbone replication, not a reproduction of the paper's numbers. The release has no per-example outputs and every Table 18 backbone is a paid API, so no paper number could be re-scored exactly. The backbone here is qwen2.5:7b-instruct-q4_K_M through Ollama 0.32.1. Every conclusion holds for this backbone and these five memorized contexts only.

## The question

Appendix Table 18 of the paper reports that at a budget of about 4K tokens, on BANKING77 with GPT-4.1-mini, BM25 top-1 retrieval scores 83.0 and a tail-truncated long-context agent 74.0, from one 100-question run with no interval. Does that edge hold with repeats and intervals, and which agent gets a given question right?

## The finding

- Amendment 2, a within-question intervention (99 held-out questions, 1,980 calls, hash-sealed locally before any call, C37). Changing the label of the nearest gold-label example to a wrong one lowers accuracy 12.3 points more than the same edit to a distant gold-label example, 95% interval +6.3 to +18.8 (+4.2 to +25.1 over the 3 contexts, C40). Giving the other agent's nearest example the gold label adds only 2.2 points over a distant edit (-0.2 to +5.1, C41). The sealed reading is (b), one direction only (C42).
- Table 18 comparison, BANKING77 (80 questions, 5 repeats each): BM25 70.5% against long context 64.3%, gap +6.3 points, 95% interval -5.3 to +18.0. Inconclusive at this size.
- Held-out association: on 99 questions from three sets never used in development, where only one agent's visible context holds the gold-label example nearest the question, that agent scores 12.5 points higher on average (+4.2 to +20.6 over questions; +0.6 to +29.3 when the 3 contexts are resampled). The agent with the match is better on 28, tied on 63 and worse on 8 of the 99. Only BM25 has the match (63 questions): +9.5 for BM25 (+0.6 to +18.4); only long context has it (36): -17.8 (-33.9 to -2.2).
- The 300 new questions (NLU, TREC Coarse, TREC Fine): BM25 minus long context -2.7 (-7.6 to +2.3), inconclusive. The 480-question pool, +1.1 (-3.1 to +5.4), mixes two model windows and is descriptive only (control: long context 54.6%, BM25 55.7%).
- Sealed primary, 180 questions (BANKING77 and CLINC150): +7.4 (-0.6 to +15.6). Inconclusive; the target fixed before the run, an interval above zero, was missed.
- Failed before the run: the long-context level on the development slice, 45.0% against the paper's 74.0, sat 29.0 points away, outside the 25-point band stated in advance. The sealed composite outcome (a) also failed: where both agents share the match status (312 of 480 questions) the gap is +0.4 (-4.9 to +5.5), past the 5-point margin.

A [post hoc shared-question sensitivity check](SHARED_QUESTION_NOTE.md) keeps the 12 overlapping TREC texts together when resampling.

FINDINGS.md has the details, the per-set numbers, the errata and what failed. CLAIMS.md and claims.json give the evidence claim by claim (C1 to C20 the sealed 180-question run, C21 to C30 amendment 1, C31 to C36, C38 and C39 the re-analysis and scope facts, C37 and C40 to C48 amendment 2 and the upstream check). `python3 validate/check_claims.py` resolves every evidence pointer and recomputes the reported numbers from results/; `--corruptions` plants 13 wrong values and one broken pointer and checks that all 14 are rejected.

## What was replicated, extended and measured

- Replicated on a local backbone: the low-budget comparison, with both agents reimplemented from the released MIT code (4,096-token sentence chunks, the in-context-learning templates, the last 4,096 tokens for long context, the top-1 BM25 chunk). Run with the model call stubbed, the released code builds the same prompts (480 of 480 per agent) and langchain_community's BM25Retriever picks the same top-1 chunk (500 of 500 questions, C47). Accuracy levels sit below the paper.
- Extended: 5 seeded repeats per question and agent, percentile bootstrap intervals over questions within dataset strata (10,000 resamples) and over contexts, three more Test-Time Learning sets, the nearest-example association and the label-edit intervention.
- Not run: the medium and high budgets, other backbones, and a label-free routing rule.
- The website: the result in order of evidence, the five-set amendment, the sealed run, and an explorer that shows for each question both agents' visible windows, the nearest example and the five repeated answers.

## Install, test, validate, rerun

```
cd environment && uv sync --frozen && cd ..
environment/.venv/bin/python -m pytest -q tests
environment/.venv/bin/python -B validate/validate_ttl.py main main
environment/.venv/bin/python -B validate/validate_a1.py main-a1 main-a1 --sealed-parse
environment/.venv/bin/python validate/validate_a2.py a2-main --record a2-main-check
python3 validate/check_claims.py
```

A validator never overwrites its record: move the existing record in results/ aside before running it again, or give validate_a2.py a new `--record` name. The upstream check runs in a scratch environment outside environment/: `uv venv --python 3.12 /tmp/s280-upstream/.venv && uv pip install --python /tmp/s280-upstream/.venv/bin/python "langchain-core<1" "langchain-community<0.4" rank-bm25==0.2.2 tiktoken==0.9.0 nltk==3.9.1 numpy==2.2.6 pandas pyarrow pyyaml python-dotenv tqdm datasets rouge-score editdistance`, then `S280_FIDELITY_OUT=/tmp/upstream-fidelity.json /tmp/s280-upstream/.venv/bin/python scripts/upstream_fidelity.py`; it needs a clone of github.com/HUST-AI-HYZ/MemoryAgentBench at commit 538026089d1a in private/repo/MemoryAgentBench (MIT; not shipped here). The validators and runs need the dataset parquet, the punkt_tab sentence data and a local Ollama server; environment/README.md gives sources, revisions and sha256 values. The historical shell launchers in `scripts/` record the original run sequence. Their original setup used a sibling `toolkit` checkout and the model/data environment above. A standalone clone includes saved outputs, analysis code and the public viewer. Start with the [saved-output replay](#running-the-scripts-from-this-repository) or the [public viewer build](website/PUBLIC_BUILD.md).

## Build and preview the site

```
cd website && npm ci && npm run build && npm run check && npm run preview
```

## Evidence labels

Primary and association numbers: actual local execution, second implementation, clean rerun. The re-analysis numbers (C31 to C36) are post-seal, descriptive, from stored outputs. Amendment 2: actual local execution, second implementation, clean rerun. Upstream check (C47): post-seal, second implementation of the prompt path. Medium and high budgets and other backbones: unrun.

## Limits

One 7B 4-bit backbone. One budget. Questions share one memorized context per set, and TREC Coarse and TREC Fine use the same 100 question texts. The nearest-example tag is a word-set Jaccard rule fixed before the seal. The released strict metric scores 0 of 1,800 outputs because the model writes "label: N"; the primary uses a lenient parse fixed before the seal, and the upstream substring match gives the same ordering.

## Licenses and credits

Our code: MIT (LICENSE). MemoryAgentBench code: MIT. Data: Hugging Face ai-hyz/MemoryAgentBench, whose card says MIT while the paper says CC BY 4.0; see DATA_AND_LICENSES.md. Site fonts, icons and kit files: THIRD_PARTY_NOTICES.md.

## Affiliation

This project is not affiliated with or endorsed by the paper's authors or their institutions.

## Running the scripts from this repository

The scripts import one helper module, prt.integrity (file hashes and run receipts), which is included in vendor/prt/. Run them from the repository root with PYTHONPATH=vendor, for example `PYTHONPATH=vendor python3 -B scripts/<script>.py`. Where a command above sets PYTHONPATH=../../toolkit, use PYTHONPATH=vendor instead.

To reproduce the [post-seal saved-output analysis](results/reanalysis-r1.json) in a disposable checkout, use Python 3.12 and the pinned NumPy 2.2.6 from the environment above. Move the existing report aside in that disposable copy, then run `PYTHONPATH=vendor python3 -B scripts/reanalysis_r1.py` from the repository root. The script reads the ten saved progress files and five prepared datasets, makes no model calls, and refuses to overwrite an existing report.
