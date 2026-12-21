# Data and licences

## Our code

MIT (LICENSE): src/, scripts/, validate/, tests/, environment/ and the website source, except the third-party files listed in THIRD_PARTY_NOTICES.md.

## Upstream code

MemoryAgentBench, https://github.com/HUST-AI-HYZ/MemoryAgentBench at commit 538026089d1a8a8eff05121d0db89b388f360eba, MIT. Its agents, chunker, templates and scorer are reimplemented in src/mab_ttl.py; no upstream file is copied.

## Dataset

- Hugging Face ai-hyz/MemoryAgentBench, revision 7ea066982b140a19337e17e60d45d4076e042faf, Test_Time_Learning parquet, sha256 5338753be48f925d03318eed66117286e3489025fabe050a547bd086cd7d79c0. Not included here; environment/README.md says how to download and check it.
- Licence conflict, unresolved: the dataset card says MIT, the paper says CC BY 4.0. This repository follows the stricter reading and credits the source.
- Rows used: BANKING77, CLINC150, NLU, TREC Coarse and TREC Fine in-context-learning sets. The underlying corpora keep their own terms; check them before reuse.
- What this repository redistributes from the dataset: question texts, visible example texts and gold labels inside results/prepared/, results/runs/ prompt files and website/public/data.json, for the questions studied.

## Model and outputs

- qwen2.5:7b-instruct-q4_K_M through Ollama 0.32.1 (model digest prefix 845dbda0ea48). Ollama pulls the model from its library under the licence on the model page; the weights are not in this repository.
- Model outputs in results/runs/ are produced by that model on the dataset inputs and are shared for checking this study.

## Sentence splitter data

NLTK punkt_tab (sha256 e57f64187974277726a3417ca6f181ec5403676c717672eef6a748a7b20e0106), downloaded from github.com/nltk/nltk_data; not included.

## Website

Fonts, icons and kit files: THIRD_PARTY_NOTICES.md.
