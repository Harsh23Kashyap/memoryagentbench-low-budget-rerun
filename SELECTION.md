# Paper selection: Julian McAuley (UCSD)

Checked 2026-12-09. Authorship comes from the arXiv API record of each paper; affiliation comes from the paper's author block or the lab's own repository. Licenses were read from the LICENSE file at the repository root of the two usual default branch names through raw.githubusercontent.com. "No LICENSE found" means neither branch had LICENSE, LICENSE.md or LICENSE.txt at the root, so the code is treated as unlicensed.

Feasibility gate: authorship verified, open access, released artifact, public data, compute that fits an Apple M4 Pro laptop (no CUDA, free tools, local open-weight models only), and a scale at which the paper's effect should still show.

Substance scores: scientific value (30), centrality to the professor (25), headroom for one new result (20), scale invariance (15), application and fit (10).

## 1. Evaluating Memory in LLM Agents via Incremental Multi-Turn Interactions (MemoryAgentBench)

- Venue and year: ICLR 2026 (OpenReview DT7JyQC3MR, decision "Accept", 26 Jan 2026); arXiv 2507.05257v4 (28 Jun 2026).
- Authors: Yuanzhe Hu, Yu Wang, Julian McAuley (third of 3, senior author; all three list University of California, San Diego; Hu and Wang are equal-contribution joint corresponding authors).
- Open access: https://arxiv.org/abs/2507.05257v4
- Code: https://github.com/HUST-AI-HYZ/MemoryAgentBench at commit 538026089d1a8a8eff05121d0db89b388f360eba, MIT License (Copyright 2026 Yuanzhe Hu). The repository also vendors copies of cognee, letta and mem0; their notices are not reproduced here and those folders are not used.
- Data: https://huggingface.co/datasets/ai-hyz/MemoryAgentBench at revision 7ea066982b140a19337e17e60d45d4076e042faf, dataset card license "mit". The paper's ethics statement instead says datasets will be released under CC BY 4.0 and that "third-party materials retain their original licenses". The source corpora (RULER QA built on SQuAD and HotpotQA, LongMemEval, the five intent-classification sets, ReDial, InfiniteBench, DetectiveQA, MQuAKE) keep their own terms.
- Per-example outputs: not released. The repository has no output folder and the dataset holds inputs only (four parquet splits and entity2id.json). Exact re-scoring of the paper's own outputs is therefore not possible.
- Gate: authorship pass; access pass; artifact pass (code plus data); data pass; compute pass at reduced scale. The released code calls paid APIs (OpenAI, Anthropic, Google) for every backbone, so the reproduction swaps in a local open-weight model through Ollama and keeps the benchmark's own chunking, prompt templates and scorer. FactConsolidation ships at 6K, 32K, 64K and 262K tokens, and the paper's own context-length table reports the long-context drop already between 32K and 64K, so the effect is testable at lengths a laptop can hold.
- Scale: the paper's headline runs use GPT-4o-mini at up to 262K tokens. Local runs at 6K and 32K are a different backbone and a shorter context; any number from them is labelled as such and is never compared to the paper's table as if it were the same setting.
- Scores: scientific value 26, centrality 22, headroom 18, scale invariance 11, application and fit 10. Total 87.
- Headroom: Table 3 reports one number per agent and task with no interval, no seed count and no significance test, while the released configs sample at temperature 0.7. Whether the paper's per-competency winners (RAG on Accurate Retrieval, long context on Test-Time Learning and Long-Range Understanding) survive resampling has not been measured.

## 2. MemoryArena: Benchmarking Agent Memory in Interdependent Multi-Session Agentic Tasks

- Venue and year: ICML 2026 (arXiv comment); arXiv 2602.16313v2.
- Authors: Zexue He, Yu Wang, Churan Zhi, Yuanzhe Hu, Tzu-Ping Chen, Lang Yin, Ze Chen, Tong Arthur Wu, Siru Ouyang, Zihan Wang, Jiaxin Pei, Julian McAuley, Yejin Choi, Alex Pentland (McAuley 12th of 14).
- Open access: https://arxiv.org/abs/2602.16313
- Code: project page https://memoryarena.github.io/ is linked from the MemoryAgentBench README; a code repository was not located (github.com/MemoryArena/MemoryArena returns 404). License unknown.
- Gate: authorship pass; access pass; artifact not verified; compute fail (multi-session tool-using agent tasks need a strong agentic backbone).
- Scores: 24, 14, 15, 5, 8. Total 66. Not chosen: artifact unverified and McAuley is not a lead author.

## 3. M+: Extending MemoryLLM with Scalable Long-Term Memory

- Venue and year: ICML 2025; arXiv 2502.00592v2.
- Authors: Yu Wang, Dmitry Krotov, Yuanzhe Hu, Yifan Gao, Wangchunshu Zhou, Julian McAuley, Dan Gutfreund, Rogerio Feris, Zexue He (McAuley 6th of 9).
- Code: https://github.com/wangyu-ustc/MemoryLLM, MIT License (Copyright 2024 Yu Wang, University of California San Diego).
- Gate: authorship pass; access pass; artifact pass; compute fail (an 8B model with trained memory pools; training and inference assume CUDA GPUs).
- Scores: 25, 18, 12, 4, 7. Total 66.

## 4. Self-Updatable Large Language Models by Integrating Context into Model Parameters (SELF-PARAM)

- Venue and year: ICLR 2025 (as cited in MemoryAgentBench); arXiv 2410.00487v2.
- Authors: Yu Wang, Xinshuang Liu, Xiusi Chen, Sean O'Brien, Junda Wu, Julian McAuley (last of 6).
- Code: https://github.com/XinshuangL/SELF-PARAM, no LICENSE found.
- Gate: authorship pass; access pass; artifact unlicensed (private use only); compute fail (parameter updates on a multi-billion-parameter model).
- Scores: 22, 20, 12, 5, 6. Total 65.

## 5. Large Scale Knowledge Washing

- Year: 2024; arXiv 2405.16720v3.
- Authors: Yu Wang, Ruihan Wu, Zexue He, Xiusi Chen, Julian McAuley (last of 5).
- Code: https://github.com/wangyu-ustc/LargeScaleWashing, no LICENSE found.
- Gate: authorship pass; access pass; artifact unlicensed; compute fail (editing 7B-scale models).
- Scores: 21, 20, 10, 5, 5. Total 61.

## 6. Large Language Models as Zero-Shot Conversational Recommenders

- Venue and year: CIKM 2023; arXiv 2308.10053v1.
- Authors: Zhankui He, Zhouhang Xie, Rahul Jha, Harald Steck, Dawen Liang, Yesu Feng, Bodhisattwa Prasad Majumder, Nathan Kallus, Julian McAuley (last of 9).
- Code: https://github.com/AaronHeee/LLMs-as-Zero-Shot-Conversational-RecSys, no LICENSE found.
- Gate: authorship pass; access pass; artifact unlicensed; compute partial (the strongest results use closed API models; small open models run locally).
- Scores: 21, 22, 13, 8, 6. Total 70.

## 7. Bridging Language and Items for Retrieval and Recommendation (BLaIR)

- Venue and year: arXiv 2403.03952v2, comment "ACL 2026".
- Authors: Yupeng Hou, Jiacheng Li, Xiangjun Fu, Zhankui He, An Yan, Xiusi Chen, Julian McAuley (last of 7).
- Code and data: https://github.com/hyp1231/AmazonReviews2023, MIT License (Copyright 2024 Yupeng Hou); Amazon Reviews 2023 on Hugging Face.
- Gate: authorship pass; access pass; artifact pass; compute pass (encoder retrieval runs on CPU at category scale).
- Scores: 22, 23, 12, 12, 5. Total 74.

## Chosen paper

Chosen: MemoryAgentBench (candidate 1), score 87 of 100, the only candidate that passes the full gate and is about how memory designs differ on which questions they answer correctly. The runner-up that also passes the gate is BLaIR (74), which is further from that question.

Plan for the reproduction, to be fixed in later stages: rebuild the benchmark's long-context agent and BM25 RAG agent around one local open-weight backbone, rerun FactConsolidation (and one Test-Time Learning set if time allows) under the paper's chunking and scorer, and report every number with its denominator and a 95% interval over questions and repeated samples.
