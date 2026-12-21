"""Amendment 1: deterministic inputs for nlu, trec_coarse and trec_fine with the sealed scripts/prepare.py logic.

No model calls. Writes results/prepared/<dataset>.json (refuses to overwrite).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import prepare  # noqa: E402
from prepare import integrity, m, PKG  # noqa: E402

A1_SOURCES = {
    "nlu": "icl_nlu_8296shot_balance",
    "trec_coarse": "icl_trec_coarse_6600shot_balance",
    "trec_fine": "icl_trec_fine_6400shot_balance",
}
m.SOURCES.update(A1_SOURCES)

if __name__ == "__main__":
    for ds in sys.argv[1:] or sorted(A1_SOURCES):
        out = prepare.prepare(ds)
        path = os.path.join(PKG, "results", "prepared", f"{ds}.json")
        with integrity.open_new(path) as f:
            json.dump(out, f, indent=1)
        print(path, out["context_tokens"], out["n_chunks"], out["n_questions"])
