"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference."""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project_data as pd  # noqa: E402

PKG = pd.PKG
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")


def main():
    data = json.load(open(DIST))
    problems = []
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif src["text"] != c["text"] or src["display_values"] != c["display_values"]:
            problems.append(f"claim {c['id']} differs from claims.json")
    if len(data["claims"]) != len(claims):
        problems.append("claims.json has claims the site data lacks")
    rest = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(rest, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("data_sha256 does not match the data")
    if data["validations"] != pd.check_validations():
        problems.append("validation list differs")
    if data["study"] != json.loads(json.dumps(pd.study_block())):
        problems.append("study block differs from results/")
    redact = pd.Redactor()
    fresh = json.loads(json.dumps(pd.build_questions(redact)))
    if len(fresh) != len(data["questions"]):
        problems.append(f"question count {len(data['questions'])} != {len(fresh)}")
    for a, b in zip(data["questions"], fresh):
        if a != b:
            keys = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
            problems.append(f"question {a.get('id')} differs in {keys}")
    if data["redaction"]["fields_checked"] != redact.fields or data["redaction"]["replaced"] != redact.count:
        problems.append("redaction counts differ")
    a = data["study"]
    if round(a["primary"]["point"] * 100, 1) != 7.4 or [round(x * 100, 1) for x in a["primary"]["ci95"]] != [-0.6, 15.6]:
        problems.append("primary gap does not round to the C1 values")
    a1 = a["amendment_1"]
    if round(a1["primary"]["point"] * 100, 1) != 1.1 or [round(x * 100, 1) for x in a1["primary"]["ci95"]] != [-3.1, 5.4]:
        problems.append("amendment pooled gap does not round to the C21 values")
    held = a1["mechanism_new"]["nn_discordant_aligned_gap"]
    if round(held["point"] * 100, 1) != 12.5 or [round(x * 100, 1) for x in held["ci95"]] != [4.2, 20.6] or held["n"] != 99:
        problems.append("held-out discordant gap does not round to the C24 values")
    r1 = a["reanalysis"]
    r1d = lambda g: [round(g["point"] * 100, 1)] + [round(x * 100, 1) for x in g["ci95"]]
    if r1d(r1["heldout_only_bm25"]["gap"]) != [9.5, 0.6, 18.4] or r1["heldout_only_bm25"]["n"] != 63:
        problems.append("held-out BM25-only gap does not round to the C31 values")
    if r1d(r1["heldout_only_lc"]["gap"]) != [-17.8, -33.9, -2.2] or r1["heldout_only_lc"]["n"] != 36:
        problems.append("held-out long-context-only gap does not round to the C31 values")
    wtl = r1["heldout_win_tie_loss"]
    if [wtl["matched_arm_better"], wtl["tied"], wtl["matched_arm_worse"]] != [28, 63, 8]:
        problems.append("held-out win, tie and loss counts differ from C32")
    if r1d(r1["heldout_aligned_contexts"]) != [12.5, 0.6, 29.3] or r1d(r1["new_300_contexts"]) != [-2.7, -9.1, 4.7]:
        problems.append("context-clustered intervals do not round to the C33 and C34 values")
    if r1["source_sha256"] != pd.sha256(os.path.join(PKG, "results", "reanalysis-r1.json")):
        problems.append("results/reanalysis-r1.json changed after the projection")
    ds1 = a1["datasets"].values()
    tot = sum(d["n"] for d in ds1)
    pooled = [round(100 * sum(d[k] * d["n"] for d in ds1) / tot, 1) for k in ("acc_lc", "acc_bm25")]
    if tot != 480 or pooled != [54.6, 55.7]:
        problems.append(f"amendment control accuracies {pooled} on {tot} do not round to the C30 values")
    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else f"PASS ({len(data['questions'])} questions, {len(data['claims'])} claims)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
