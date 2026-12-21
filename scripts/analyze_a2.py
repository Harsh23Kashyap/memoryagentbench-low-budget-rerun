"""Amendment 2 analysis: removal and insertion effects of the nearest-example edit, with distant-edit controls.

Usage: analyze_a2.py --run results/runs/a2-main --edits results/prepared/a2-edits.json --out a2-main
Unedited accuracies come from the sealed amendment 1 main run (same prompts, seeds and settings).
Writes results/analysis-<out>.json (refuses to overwrite).
"""
import argparse
import json
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

MARGIN = 0.05
EPS = 1e-9
B = 10000
STREAM = 20261209


def boot(groups):
    rng = np.random.default_rng(STREAM)
    arrays = [np.asarray(g, float) for g in groups if len(g)]
    total = sum(len(x) for x in arrays)
    if not total:
        return None
    point = sum(x.sum() for x in arrays) / total
    stats = np.empty(B)
    for i in range(B):
        stats[i] = sum(x[rng.integers(0, len(x), len(x))].sum() for x in arrays) / total
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return {"point": float(point), "ci95": [float(lo), float(hi)], "n": int(total)}


def cluster(groups):
    rng = np.random.default_rng(STREAM)
    arrays = [np.asarray(g, float) for g in groups if len(g)]
    k = len(arrays)
    stats = np.empty(B)
    for i in range(B):
        num = den = 0.0
        for j in rng.integers(0, k, k):
            x = arrays[j]
            num += x[rng.integers(0, len(x), len(x))].sum()
            den += len(x)
        stats[i] = num / den
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return {"ci95": [float(lo), float(hi)], "clusters": k}


def above(ci):
    return round(ci[0], 9) > EPS


def inside(ci):
    return -MARGIN <= round(ci[0], 9) and round(ci[1], 9) <= MARGIN


def verdict(r_ci, i_ci):
    if above(r_ci) and above(i_ci):
        return "(a) both effects above zero: the nearest example drives the answer for this backbone"
    if inside(r_ci) and inside(i_ci):
        return "(c) both effects inside the 5-point margin: the association is not causal for this backbone"
    if above(r_ci) or above(i_ci):
        return "(b) one direction only: " + ("removal" if above(r_ci) else "insertion") + " effect above zero, the other not"
    return "(d) inconclusive"


def sealed_acc(ds, arm):
    acc = defaultdict(list)
    with open(os.path.join(PKG, "results", "runs", f"main-a1-{ds}-{arm}-low", "progress.jsonl")) as f:
        for line in f:
            r = json.loads(line)
            if r["error"] is None:
                acc[r["qi"]].append(1.0 if r["lenient_em"] else 0.0)
    return {q: float(np.mean(v)) for q, v in acc.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--edits", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    edits = json.load(open(os.path.join(PKG, a.edits)))
    first = {}
    n_calls = n_err = n_parsed = 0
    with open(os.path.join(PKG, a.run, "progress.jsonl")) as f:
        for line in f:
            r = json.loads(line)
            n_calls += 1
            if r["error"] is not None:
                n_err += 1
                continue
            key = (r["dataset"], r["qi"], r["condition"], r["repeat"])
            if key in first:
                continue
            first[key] = r
            n_parsed += r["parsed"] is not None
    ok = len(first)
    cell = defaultdict(lambda: defaultdict(list))
    for (ds, qi, cond, rep), r in first.items():
        cell[(ds, qi)][cond].append(r)
    sealed = {(ds, arm): sealed_acc(ds, arm) for ds in ("nlu", "trec_coarse", "trec_fine") for arm in ("lc", "bm25")}
    contrasts = {k: defaultdict(list) for k in ("removal", "insertion", "removal_total", "insertion_total",
                                                "far_remove_vs_original", "far_insert_vs_original",
                                                "decoy_copy_near_minus_far", "old_label_kept_near_minus_far")}
    by_arm = {k: defaultdict(lambda: defaultdict(list)) for k in ("removal", "insertion")}
    level = defaultdict(list)
    for row in edits["questions"]:
        ds, qi = row["dataset"], row["qi"]
        cs = cell.get((ds, qi), {})
        if not all(cs.get(c) for c in edits["conditions"]):
            continue
        acc = {c: float(np.mean([x["lenient_em"] for x in cs[c]])) for c in edits["conditions"]}
        decoy = {c: float(np.mean([x["parsed"] == row["decoy"] for x in cs[c]])) for c in ("near_remove", "far_remove")}
        kept = {c: float(np.mean([x["parsed"] == row["conditions"][c]["old_label"] for x in cs[c]])) for c in ("near_insert", "far_insert")}
        orig_m = sealed[(ds, row["matched_arm"])][qi]
        orig_u = sealed[(ds, row["unmatched_arm"])][qi]
        contrasts["removal"][ds].append(acc["far_remove"] - acc["near_remove"])
        contrasts["insertion"][ds].append(acc["near_insert"] - acc["far_insert"])
        contrasts["removal_total"][ds].append(orig_m - acc["near_remove"])
        contrasts["insertion_total"][ds].append(acc["near_insert"] - orig_u)
        contrasts["far_remove_vs_original"][ds].append(acc["far_remove"] - orig_m)
        contrasts["far_insert_vs_original"][ds].append(acc["far_insert"] - orig_u)
        contrasts["decoy_copy_near_minus_far"][ds].append(decoy["near_remove"] - decoy["far_remove"])
        contrasts["old_label_kept_near_minus_far"][ds].append(kept["near_insert"] - kept["far_insert"])
        by_arm["removal"][row["matched_arm"]][ds].append(acc["far_remove"] - acc["near_remove"])
        by_arm["insertion"][row["unmatched_arm"]][ds].append(acc["near_insert"] - acc["far_insert"])
        for c in edits["conditions"]:
            level[c].append(acc[c])
        level["original_matched"].append(orig_m)
        level["original_unmatched"].append(orig_u)
        level["decoy_rate_near_remove"].append(decoy["near_remove"])
        level["decoy_rate_far_remove"].append(decoy["far_remove"])
    res = {"label": "amendment 2 analysis (sealed AMENDMENT-2.md)", "run": a.run, "edits": a.edits,
           "inputs": {os.path.join(a.run, "progress.jsonl"): integrity.sha256_file(os.path.join(PKG, a.run, "progress.jsonl")),
                      a.edits: integrity.sha256_file(os.path.join(PKG, a.edits))},
           "margin": MARGIN, "bootstrap_resamples": B, "resampling_stream": STREAM,
           "calls": n_calls, "call_errors": n_err, "error_share": n_err / n_calls if n_calls else None,
           "parse_rate": n_parsed / ok if ok else None, "questions_complete": sum(len(v) for v in contrasts["removal"].values()),
           "levels": {k: float(np.mean(v)) for k, v in level.items()}, "contrasts": {}, "by_arm": {}}
    for k, groups in contrasts.items():
        g = [groups[d] for d in sorted(groups)]
        res["contrasts"][k] = {**boot(g), "context_clustered": cluster(g),
                               "per_dataset": {d: boot([groups[d]]) for d in sorted(groups)}}
    for k, arms in by_arm.items():
        res["by_arm"][k] = {arm: boot([arms[arm][d] for d in sorted(arms[arm])]) for arm in sorted(arms)}
    failed = []
    if res["error_share"] is not None and res["error_share"] > 0.02:
        failed.append("more than 2% call errors")
    if res["parse_rate"] is not None and res["parse_rate"] < 0.90:
        failed.append("parse rate under 90%")
    res["failure"] = failed
    res["verdict"] = verdict(res["contrasts"]["removal"]["ci95"], res["contrasts"]["insertion"]["ci95"])
    path = os.path.join(PKG, "results", f"analysis-{a.out}.json")
    with integrity.open_new(path) as f:
        json.dump(res, f, indent=1)
    print(json.dumps({"verdict": res["verdict"], "removal": res["contrasts"]["removal"]["ci95"],
                      "insertion": res["contrasts"]["insertion"]["ci95"], "failure": failed}, indent=1))


if __name__ == "__main__":
    main()
