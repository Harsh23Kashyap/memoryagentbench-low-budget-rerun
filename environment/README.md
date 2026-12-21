# Environment setup on a fresh machine

Needs macOS or Linux, uv, Ollama, about 6 GB of disk for the model and data, and no API keys.

1. Python environment:
   ```
   cd environment && uv sync --frozen
   ```
   This installs the versions in uv.lock (Python 3.12, numpy 2.2.6, pandas 2.2.3, pyarrow 20.0.0, scipy 1.15.3, pytest 8.4.1, tiktoken 0.9.0, rank-bm25 0.2.2, nltk 3.9.1).
2. Shared cache: the code expects ../../cache. On another machine change `CACHE` at the top of src/mab_ttl.py (this changes a sealed file, so record it as an amendment). The same laptop path is written into `PARQUET` at the top of validate/validate_ttl.py, validate/validate_a1.py and validate/validate_a2.py, into the toolkit `sys.path` line of the Python files in scripts/, and into the `PKG=` and `cd` lines of the shell files in scripts/; change those too. The offline steps in codex-tasks.json (manifest, seals, claim gates, check_claims.py) read none of them and run from any path.
3. Data: download the Test_Time_Learning parquet from Hugging Face dataset ai-hyz/MemoryAgentBench at revision 7ea066982b140a19337e17e60d45d4076e042faf into `<cache>/datasets/ai-hyz-MemoryAgentBench-7ea0669/` and check sha256 5338753be48f925d03318eed66117286e3489025fabe050a547bd086cd7d79c0. The runner refuses a mismatch.
4. Sentence splitter data: download punkt_tab.zip (sha256 e57f64187974277726a3417ca6f181ec5403676c717672eef6a748a7b20e0106) from https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/tokenizers/punkt_tab.zip and unzip it into `<cache>/nltk_data/tokenizers/`.
5. Model server, bound to localhost only:
   ```
   OLLAMA_HOST=127.0.0.1:11434 OLLAMA_MODELS=<cache>/ollama-models OLLAMA_NUM_PARALLEL=1 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_KEEP_ALIVE=60m ollama serve
   OLLAMA_HOST=127.0.0.1:11434 ollama pull qwen2.5:7b-instruct-q4_K_M
   ```
   The runner checks that the model digest starts with 845dbda0ea48.
6. Check: `environment/.venv/bin/python -m pytest -q tests` (12 tests).
7. Inputs and sealed runs: `environment/.venv/bin/python scripts/prepare.py banking77` and `... clinc150` (already present in results/prepared), then `sh scripts/run_sealed.sh main` and later `sh scripts/run_sealed.sh rerun`.
