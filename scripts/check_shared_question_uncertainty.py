"""Post hoc sensitivity check for shared TREC question texts.

Uses saved A2 outputs only. Resamples distinct question-text hashes within
membership strata, keeping coarse/fine observations together. It does not
replace the sealed analysis or run a model.
"""
import argparse
from collections import defaultdict
import json
import hashlib
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ("nlu", "trec_coarse", "trec_fine")
CONDITIONS = ("near_remove", "far_remove", "near_insert", "far_insert")

def load():
    prepared = {}
    for ds in DATASETS:
        doc = json.loads((ROOT / f"results/prepared/{ds}.json").read_text())
        prepared[ds] = {r["qi"]: r["question_sha256"] for r in doc["questions"]}
    design = json.loads((ROOT / "results/prepared/a2-edits.json").read_text())["questions"]
    allowed = {(r["dataset"], r["qi"]) for r in design}
    records = defaultdict(dict)
    with (ROOT / "results/runs/a2-main/progress.jsonl").open() as f:
        for line in f:
            r = json.loads(line)
            key = r["dataset"], r["qi"]
            if key not in allowed or r["error"] is not None:
                raise ValueError("unexpected or failed record")
            cell = r["condition"], r["repeat"]
            if cell in records[key]:
                raise ValueError("duplicate record")
            records[key][cell] = bool(r["lenient_em"])
    if set(records) != allowed:
        raise ValueError("missing question")
    by_hash = defaultdict(dict)
    for ds, qi in sorted(allowed):
        cells = records[(ds, qi)]
        if set(cells) != {(c, r) for c in CONDITIONS for r in range(5)}:
            raise ValueError("incomplete question")
        means = {c: np.mean([cells[c, r] for r in range(5)]) for c in CONDITIONS}
        h = prepared[ds][qi]
        if ds in by_hash[h]:
            raise ValueError("duplicate question text within dataset")
        by_hash[h][ds] = np.array([means["far_remove"] - means["near_remove"],
                                   means["near_insert"] - means["far_insert"]])
    return by_hash

def analyze(by_hash, draws=10000, seed=20261209):
    strata = defaultdict(list)
    for values in by_hash.values():
        membership = tuple(sorted(values))
        strata[membership].append((sum(values.values()), len(values)))
    rng = np.random.default_rng(seed)
    samples = np.zeros((draws, 2))
    total = np.zeros(2)
    n = 0
    for membership, entries in sorted(strata.items()):
        vals = np.array([x for x, _ in entries])
        total += vals.sum(axis=0)
        n += sum(k for _, k in entries)
        # All members of a stratum have the same dataset membership.
        idx = rng.integers(0, len(vals), size=(draws, len(vals)))
        samples += vals[idx].sum(axis=1)
    samples /= n
    return {"scope": "Post hoc sensitivity on saved A2 outputs; shared question texts resampled together within dataset-membership strata.",
            "question_dataset_rows": n, "distinct_question_hashes": len(by_hash),
            "strata": {"+".join(k):len(v) for k,v in sorted(strata.items())},
            "draws": draws, "seed": seed,
            "effects": {name: {"point": float(total[i]/n),
                               "ci95": np.percentile(samples[:, i], [2.5,97.5]).tolist()}
                        for i,name in enumerate(("removal","insertion"))}}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a=ap.parse_args()
    result=analyze(load())
    inputs = [f"results/prepared/{ds}.json" for ds in DATASETS] + [
        "results/prepared/a2-edits.json", "results/runs/a2-main/progress.jsonl",
        "results/analysis-a2-main.json"]
    result["input_sha256"] = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in inputs}
    sealed=json.loads((ROOT / "results/analysis-a2-main.json").read_text())
    for name in ("removal","insertion"):
        assert abs(result["effects"][name]["point"]-sealed["contrasts"][name]["point"]) < 1e-12
    target=ROOT / "results/shared-question-sensitivity.json"
    data=json.dumps(result,indent=2,allow_nan=False)+"\n"
    if a.check:
        if target.read_text()!=data: raise SystemExit("saved sensitivity differs")
    else:
        with target.open("x") as f:f.write(data)
    print(data)

if __name__ == "__main__":
    main()
