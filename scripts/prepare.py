"""Build the deterministic inputs for one dataset: chunks, contexts per budget, BM25 picks and gold-label support.

No model calls. Writes results/prepared/<dataset>.json (refuses to overwrite).
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")

import mab_ttl as m  # noqa: E402
from prt import integrity  # noqa: E402


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def prepare(dataset):
    if integrity.sha256_file(m.TTL_PARQUET) != m.TTL_SHA256:
        raise SystemExit("Test_Time_Learning parquet hash mismatch")
    context, questions, answers = m.load_ttl(dataset)
    chunks = m.chunk_text_into_sentences(context)
    wrapped = [m.wrap(c) for c in chunks]
    index = m.BM25Index(wrapped)
    out = {"dataset": dataset, "n_questions": len(questions), "context_chars": len(context),
           "context_tokens": m.n_tokens(context), "n_chunks": len(chunks),
           "chunk_tokens": [m.n_tokens(c) for c in chunks], "budgets": {}, "questions": []}
    lc = {b: m.lc_context(chunks, cfg["lc_tokens"]) for b, cfg in m.BUDGETS.items()}
    for b, cfg in m.BUDGETS.items():
        out["budgets"][b] = {**cfg, "lc_context_sha256": sha(lc[b]), "lc_context_tokens": m.n_tokens(lc[b])}
    for qi, (q, a) in enumerate(zip(questions, answers)):
        rec = {"qi": qi, "gold": a, "question_sha256": sha(q)}
        _, message = m.rag_prompt([], q)
        for b, cfg in m.BUDGETS.items():
            idx, scores = index.top(message, cfg["bm25_k"])
            retrieved = "\n".join(wrapped[i] for i in idx)
            s_rag, n_rag, u_rag = m.label_support(retrieved, a)
            s_lc, n_lc, u_lc = m.label_support(lc[b], a)
            prompt_rag, _ = m.rag_prompt([wrapped[i] for i in idx], q)
            rec[b] = {"nn_match_bm25": m.nearest_example_label(retrieved, q) in a,
                      "nn_match_lc": m.nearest_example_label(lc[b], q) in a,
                      "bm25_idx": idx, "bm25_scores": scores,
                      "support_bm25": s_rag, "examples_bm25": n_rag, "labels_bm25": u_rag,
                      "support_lc": s_lc, "examples_lc": n_lc, "labels_lc": u_lc,
                      "prompt_tokens_bm25": m.n_tokens(prompt_rag),
                      "prompt_tokens_lc": m.n_tokens(m.lc_prompt(lc[b], q))}
        out["questions"].append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset", choices=sorted(m.SOURCES))
    a = ap.parse_args()
    out = prepare(a.dataset)
    path = os.path.join(PKG, "results", "prepared", f"{a.dataset}.json")
    with integrity.open_new(path) as f:
        json.dump(out, f, indent=1)
    print(path, out["context_tokens"], out["n_chunks"])


if __name__ == "__main__":
    main()
