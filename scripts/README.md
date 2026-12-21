# scripts

Run from the package folder with environment/.venv/bin/python.

- prepare.py, prepare_a1.py: build the sealed prepared inputs in results/prepared (chunks, visible windows, nearest-example tags) from the dataset parquet.
- run_arm.py, run_arm_a1.py: one agent on one dataset at one budget, 5 seeded repeats per question, through the local Ollama server; writes results/runs/<name>/ with progress, receipts, prompts and done.json, and refuses an existing directory.
- analyze.py: paired gap, stratified bootstrap intervals (10,000 resamples) and the mechanism split, into results/analysis-<tag>.json.
- check_run.py: call counts, errors, parse rate and seed uniqueness for a run.
- diagnose_mechanism.py: the post-seal four-way match table (authored diagnostic, no intervals).
- run_sealed.sh, run_sealed_a1.sh: the sealed run orders for the primary and amendment 1.
- rerun_clean.sh, rerun_clean_a1.sh: the clean reruns in a fresh venv with env -i.
- a1_chain.sh: the detached chain (not sealed) that waited for the window check, ran amendment 1 main, built the fresh venv and ran the clean rerun.

Sealed files are listed in results/freeze.json and results/freeze-a1.json; editing one breaks its seal.
