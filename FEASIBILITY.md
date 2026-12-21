# FEASIBILITY

Checked 2026-12-09 on an Apple M4 Pro (14 cores, 48 GB unified memory), macOS Darwin 25.6.0, 54 GB free disk at the start.

## Tools and versions

- Python 3.12.13 in a uv 0.11.31 virtual environment at environment/.venv (312 MB, not shipped). Pins in environment/pyproject.toml, lock in environment/uv.lock (sha256 4631beda6889fc66f4d07923a6b86ad7d89741cc59b571004acb609e6feccdfb): numpy 2.2.6, pandas 2.2.3, pyarrow 20.0.0, scipy 1.15.3, pytest 8.4.1, tiktoken 0.9.0, rank-bm25 0.2.2, nltk 3.9.1.
- Ollama 0.32.1 (Homebrew), server started with OLLAMA_HOST=127.0.0.1:11434, OLLAMA_MODELS in the shared cache, OLLAMA_NUM_PARALLEL=1, OLLAMA_MAX_LOADED_MODELS=1.
- Model: qwen2.5:7b-instruct-q4_K_M, Ollama manifest digest prefix 845dbda0ea48, GGUF blob sha256 2bada8a7450677000f678be90653b85d364de7db25eb5ea54136ada5f3933730 (4,683,073,952 bytes), 7.6B parameters, Q4_K_M, context length 32,768. License blob sha256 832dd9e00a68dd83b3c3fb9f5588dad7dcf337a0db50f7d9483f310cd292e92e (the blob is the Apache License 2.0 text).

## Install commands actually used

```
cd environment && uv lock && uv sync
OLLAMA_HOST=127.0.0.1:11434 OLLAMA_MODELS=<cache>/ollama-models OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_KEEP_ALIVE=60m ollama serve
OLLAMA_HOST=127.0.0.1:11434 ollama pull qwen2.5:7b-instruct-q4_K_M
curl -L -o <cache>/datasets/ai-hyz-MemoryAgentBench-7ea0669/Test_Time_Learning-00000-of-00001.parquet https://huggingface.co/datasets/ai-hyz/MemoryAgentBench/resolve/7ea066982b140a19337e17e60d45d4076e042faf/data/Test_Time_Learning-00000-of-00001.parquet
curl -L -o <cache>/nltk_data/tokenizers/punkt_tab.zip https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/tokenizers/punkt_tab.zip
```

`<cache>` is ../../cache. The tiktoken o200k_base file downloads itself on first use into `<cache>/tiktoken`.

## Pinned inputs

| Input | Revision | sha256 |
|---|---|---|
| Test_Time_Learning parquet | HF ai-hyz/MemoryAgentBench 7ea066982b140a19337e17e60d45d4076e042faf | 5338753be48f925d03318eed66117286e3489025fabe050a547bd086cd7d79c0 (matches the LFS pointer) |
| Conflict_Resolution parquet (downloaded, not used) | same | 24d5c3f09ce0ce15625cb9f8a98f44f0d864ca6c94d7b4ad04eb697ca3a5ff45 |
| punkt_tab.zip | nltk_data gh-pages branch, fetched 2026-12-09 | e57f64187974277726a3417ca6f181ec5403676c717672eef6a748a7b20e0106 |
| tiktoken o200k_base | openaipublic blob, cached as fb374d419588a4632f3f557e76b4b70aebbca790 | 446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d |
| Upstream code (read, reimplemented) | github.com/HUST-AI-HYZ/MemoryAgentBench 538026089d1a8a8eff05121d0db89b388f360eba | MIT |

## Preflight results

- Unit tests: `environment/.venv/bin/python -m pytest -q tests` printed 12 passed.
- Data: BANKING77 106,278 o200k tokens, 26 chunks, 5,897 examples, 77 labels, 100 questions; CLINC150 104,972 tokens, 27 chunks, 151 labels, 100 questions.
- Throughput (actual local execution, development runs): a low-budget call with a new prompt prefix of about 4.5K tokens takes 26 s of prefill when nothing is cached; BM25 low averaged 8.2 s per question over 20 questions because only 10 distinct top-1 chunks occur and Ollama reuses the cached prefix; a repeat of the same prompt with a new seed costs about 0.03 s of prefill. A medium-budget BM25 call (17,697 prompt tokens) took 112.6 s of prefill.
- Estimate for the sealed runs (proposed, not measured): BANKING77 80 questions and CLINC150 100 questions, two arms, 5 repeats, 1,800 calls; about 30 minutes, and the same again for the clean rerun.

## What does not fit

- Medium budget (16K tokens, top-4) for BM25: about 100 s per question, 2 to 3 hours per dataset. Unrun.
- High budget (full 106K context): beyond the 32,768-token window of the local model. Unrun.
- The paper's backbone (GPT-4.1-mini) is a paid API. Not used.

## Assumption not checked against source

The BM25 arm reproduces langchain_community BM25Retriever (BM25Okapi defaults over whitespace-split text, numpy argsort top-k) from the retriever's documented behaviour; the langchain_community source was not read in this session.
