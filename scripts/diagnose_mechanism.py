"""Post-seal descriptive breakdown of the main run (authored diagnostic, not a registered test).

Splits the discordant questions by which arm's visible context holds the gold-label nearest example,
and counts per-question winners on mean accuracy over the 5 repeats. Writes results/diagnostic-mechanism.json.
"""
import json
import os
from collections import defaultdict

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COHORT = {"banking77": range(20, 100), "clinc150": range(100)}


def per_question_acc(run_dir):
    acc = defaultdict(list)
    with open(os.path.join(PKG, "results", "runs", run_dir, "progress.jsonl")) as f:
        for line in f:
            r = json.loads(line)
            acc[r["qi"]].append(1.0 if r["lenient_em"] else 0.0)
    return {qi: sum(v) / len(v) for qi, v in acc.items()}


def summarise(rows):
    n = len(rows)
    if not n:
        return {"n": 0}
    lc = sum(r["lc"] for r in rows) / n
    bm = sum(r["bm25"] for r in rows) / n
    return {
        "n": n,
        "acc_lc": round(lc, 4),
        "acc_bm25": round(bm, 4),
        "gap_bm25_minus_lc": round(bm - lc, 4),
        "questions_bm25_better": sum(r["bm25"] > r["lc"] for r in rows),
        "questions_lc_better": sum(r["lc"] > r["bm25"] for r in rows),
        "questions_tied": sum(r["lc"] == r["bm25"] for r in rows),
    }


out = {"label": "authored diagnostic", "note": "post-seal, descriptive, no interval; unit is the question, accuracy is the mean of 5 repeats", "datasets": {}}
pooled = defaultdict(list)
for ds, cohort in COHORT.items():
    prep = {q["qi"]: q["low"] for q in json.load(open(os.path.join(PKG, "results", "prepared", f"{ds}.json")))["questions"]}
    lc = per_question_acc(f"main-{ds}-lc-low")
    bm = per_question_acc(f"main-{ds}-bm25-low")
    groups = defaultdict(list)
    for qi in cohort:
        p = prep[qi]
        key = {(True, True): "both_match", (False, False): "neither_match",
               (True, False): "only_bm25_match", (False, True): "only_lc_match"}[(p["nn_match_bm25"], p["nn_match_lc"])]
        row = {"lc": lc[qi], "bm25": bm[qi]}
        groups[key].append(row)
        groups["all"].append(row)
        pooled[key].append(row)
        pooled["all"].append(row)
    out["datasets"][ds] = {k: summarise(v) for k, v in sorted(groups.items())}
out["pooled"] = {k: summarise(v) for k, v in sorted(pooled.items())}

with open(os.path.join(PKG, "results", "diagnostic-mechanism.json"), "w") as f:
    json.dump(out, f, indent=1)
print(json.dumps(out["pooled"], indent=1))
