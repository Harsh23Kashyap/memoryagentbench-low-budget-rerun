"""Primary and secondary analysis for the sealed low-budget comparison.

Usage: analyze.py --out <name> --pair <dataset> <lc_run_dir> <bm25_run_dir> [--pair ...]
Run dirs are relative to the package. Writes results/analysis-<name>.json (refuses to overwrite).
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, "../../toolkit")

from prt import integrity  # noqa: E402

MARGIN = 0.05
EPS = 1e-9
B = 10000
RNG_SEED = 20261209


def per_question(run_dir, metric="lenient_em"):
    acc, flips, n_err = {}, {}, 0
    with open(os.path.join(PKG, run_dir, "progress.jsonl")) as f:
        for line in f:
            r = json.loads(line)
            if r["error"] is not None:
                n_err += 1
                continue
            acc.setdefault(r["qi"], []).append(bool(r[metric]))
    means = {q: float(np.mean(v)) for q, v in acc.items()}
    flips = {q: len(set(v)) > 1 for q, v in acc.items()}
    return means, flips, n_err


def stratified_bootstrap(values_by_stratum, b=B, seed=RNG_SEED):
    """Percentile interval for the pooled mean, resampling questions within each stratum."""
    rng = np.random.default_rng(seed)
    arrays = [np.asarray(v, dtype=float) for v in values_by_stratum if len(v)]
    total = sum(len(a) for a in arrays)
    stats = np.empty(b)
    for i in range(b):
        stats[i] = sum(a[rng.integers(0, len(a), len(a))].sum() for a in arrays) / total
    point = sum(a.sum() for a in arrays) / total
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return {"point": float(point), "ci95": [float(lo), float(hi)], "n": int(total)}


def classify(ci, margin=MARGIN):
    lo, hi = round(ci[0], 9), round(ci[1], 9)
    if -margin <= lo and hi <= margin:
        return "tie (interval inside the equivalence margin)"
    if lo > EPS:
        return "bm25 better (interval above zero)"
    if hi < -EPS:
        return "long context better (interval below zero)"
    return "inconclusive"


def analyze(pairs):
    out = {"margin": MARGIN, "bootstrap_resamples": B, "rng_seed": RNG_SEED, "datasets": {}}
    diffs, conc, disc_aligned, disc_all = [], [], [], []
    for dataset, lc_dir, bm_dir in pairs:
        prep = json.load(open(os.path.join(PKG, "results", "prepared", f"{dataset}.json")))
        nn = {q["qi"]: q["low"] for q in prep["questions"]}
        ds = {}
        for metric in ("lenient_em", "strict_em"):
            lc, lc_flip, lc_err = per_question(lc_dir, metric)
            bm, bm_flip, bm_err = per_question(bm_dir, metric)
            qs = sorted(set(lc) & set(bm))
            d = [bm[q] - lc[q] for q in qs]
            ds[metric] = {"acc_lc": float(np.mean([lc[q] for q in qs])), "acc_bm25": float(np.mean([bm[q] for q in qs])),
                          "gap": stratified_bootstrap([d]), "n_questions": len(qs),
                          "errors_lc": lc_err, "errors_bm25": bm_err,
                          "flip_share_lc": float(np.mean([lc_flip[q] for q in qs])),
                          "flip_share_bm25": float(np.mean([bm_flip[q] for q in qs]))}
            if metric == "lenient_em":
                diffs.append(d)
                c = [bm[q] - lc[q] for q in qs if nn[q]["nn_match_bm25"] == nn[q]["nn_match_lc"]]
                a = [(bm[q] - lc[q]) if nn[q]["nn_match_bm25"] else (lc[q] - bm[q])
                     for q in qs if nn[q]["nn_match_bm25"] != nn[q]["nn_match_lc"]]
                conc.append(c)
                disc_aligned.append(a)
                disc_all.append([bm[q] - lc[q] for q in qs if nn[q]["nn_match_bm25"] != nn[q]["nn_match_lc"]])
                ds["nn_concordant_gap"] = stratified_bootstrap([c])
                ds["nn_discordant_aligned_gap"] = stratified_bootstrap([a]) if a else None
                ds["support_mean_lc"] = float(np.mean([nn[q]["support_lc"] for q in qs]))
                ds["support_mean_bm25"] = float(np.mean([nn[q]["support_bm25"] for q in qs]))
                ds["nn_match_rate_lc"] = float(np.mean([nn[q]["nn_match_lc"] for q in qs]))
                ds["nn_match_rate_bm25"] = float(np.mean([nn[q]["nn_match_bm25"] for q in qs]))
        out["datasets"][dataset] = ds
    primary = stratified_bootstrap(diffs)
    out["primary"] = {"endpoint": "pooled paired gap, BM25 top-1 minus long-context tail, lenient accuracy, low budget",
                      **primary, "verdict": classify(primary["ci95"]), "paper_table18_gap": 0.09}
    out["mechanism"] = {"nn_concordant_gap": stratified_bootstrap(conc),
                        "nn_discordant_aligned_gap": stratified_bootstrap(disc_aligned),
                        "nn_discordant_gap": stratified_bootstrap(disc_all)}
    out["mechanism"]["nn_concordant_verdict"] = classify(out["mechanism"]["nn_concordant_gap"]["ci95"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--pair", nargs=3, action="append", required=True, metavar=("DATASET", "LC_DIR", "BM25_DIR"))
    a = ap.parse_args(argv)
    res = analyze(a.pair)
    path = os.path.join(PKG, "results", f"analysis-{a.out}.json")
    with integrity.open_new(path) as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res["primary"], indent=1))


if __name__ == "__main__":
    main()
