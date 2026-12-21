"""Check a comparison downloaded from the explorer against the site's data.json.

Usage: python3 website/tools/check_export.py <export.json> [data.json]
Exit 0 when the export's provenance and every value match the data it came from, 1 otherwise.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA = [os.path.join(HERE, "..", "dist", "data.json"), os.path.join(HERE, "..", "public", "data.json")]


def body_sha(data):
    rest = {k: v for k, v in data.items() if k != "data_sha256"}
    return hashlib.sha256(json.dumps(rest, sort_keys=True).encode()).hexdigest()


def check(export, data):
    problems = []
    if body_sha(data) != data.get("data_sha256"):
        problems.append("data.json does not match its own data_sha256")
    for key in ("schema", "package_version", "data_sha256"):
        if export.get(key) != data.get(key):
            problems.append(f"{key} differs: export {export.get(key)!r}, data {data.get(key)!r}")
    claim_ids = {c["id"] for c in data["claims"]}
    if not export.get("claim_ids") or not set(export["claim_ids"]) <= claim_ids:
        problems.append(f"claim ids not in data.json: {sorted(set(export.get('claim_ids') or []) - claim_ids)}")
    if export.get("kind") != "question-comparison":
        problems.append("kind is not question-comparison")
    q = export.get("question", {})
    src = next((x for x in data["questions"] if x["id"] == q.get("id")), None)
    if src is None:
        return problems + [f"question {q.get('id')!r} is not in data.json"]
    for key in ("dataset", "qi", "text", "gold", "group"):
        if q.get(key) != src[key]:
            problems.append(f"question.{key} differs")
    scores = {}
    for arm in ("lc", "bm25"):
        a, w = export.get("agents", {}).get(arm, {}), src[arm]
        for key in ("outputs", "correct", "seeds", "match", "n_examples"):
            if a.get(key) != w[key]:
                problems.append(f"agents.{arm}.{key} differs")
        if a.get("nearest_label") != w["nearest"]["label"]:
            problems.append(f"agents.{arm}.nearest_label differs")
        if a.get("gold_examples") != len(w["gold_pos"]):
            problems.append(f"agents.{arm}.gold_examples differs")
        scores[arm] = sum(w["correct"])
        if a.get("accuracy") != scores[arm] / 5:
            problems.append(f"agents.{arm}.accuracy is not {scores[arm]} of 5")
    expected = "bm25" if scores["bm25"] > scores["lc"] else "lc" if scores["lc"] > scores["bm25"] else "tie"
    if export.get("winner") != expected:
        problems.append(f"winner is {export.get('winner')!r}, expected {expected!r}")
    return problems


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip())
        return 2
    export = json.load(open(sys.argv[1]))
    path = sys.argv[2] if len(sys.argv) > 2 else next((p for p in DEFAULT_DATA if os.path.exists(p)), None)
    if path is None:
        print("FAIL no data.json found; build the site first")
        return 1
    problems = check(export, json.load(open(path)))
    for p in problems:
        print("FAIL", p)
    print("export check", "FAIL" if problems else f"PASS ({export['question']['id']}, winner {export['winner']})")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
