# src

mab_ttl.py reimplements the parts of the MemoryAgentBench code (MIT, commit 538026089d1a8a8eff05121d0db89b388f360eba) this study needs: the sentence chunker, the in-context-learning memorize and query templates, the long-context tail agent, the BM25 top-1 agent, the exact-match scorer and the lenient "label: N" parse. It is sealed in results/freeze.json. `CACHE` at the top points at the shared data folder; changing it on another machine changes a sealed file, so record that as an amendment.
