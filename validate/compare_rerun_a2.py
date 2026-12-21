"""Compare the amendment 2 clean rerun with the main amendment 2 run, output by output (AMENDMENT-2.md tolerance).

Reads results/runs/a2-main and results/runs/a2-rerun progress files and both analysis files; imports no
package code. Tolerance: each condition's mean accuracy within 2 points, R and I within 2 points, sealed
reading unchanged. Writes results/rerun-a2.json (refuses to overwrite).
"""
import json
import os
import re

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONDITIONS = ("near_remove", "far_remove", "near_insert", "far_insert")


def first_ok(tag):
    out = {}
    with open(os.path.join(PKG, "results", "runs", tag, "progress.jsonl")) as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                k = (r["dataset"], r["qi"], r["condition"], r["repeat"])
                if r["error"] is None and k not in out:
                    out[k] = r
    return out


def lenient(output, gold):
    first = (output or "").strip().split("\n", 1)[0]
    m = re.match(r"\s*(?:label\s*:?\s*)?(\d+)\b", first, flags=re.IGNORECASE)
    return bool(m) and m.group(1) in gold


def main():
    out_path = os.path.join(PKG, "results", "rerun-a2.json")
    if os.path.exists(out_path):
        raise SystemExit("results/rerun-a2.json exists")
    a, b = first_ok("a2-main"), first_ok("a2-rerun")
    keys = sorted(set(a) | set(b))
    both = [k for k in keys if k in a and k in b]
    same_out = sum(a[k]["output"] == b[k]["output"] for k in both)
    same_prompt = sum(a[k]["prompt_sha256"] == b[k]["prompt_sha256"] and a[k]["seed"] == b[k]["seed"] for k in both)
    cond = {}
    for c in CONDITIONS:
        ka = [k for k in a if k[2] == c]
        kb = [k for k in b if k[2] == c]
        acc_a = sum(lenient(a[k]["output"], a[k]["gold"]) for k in ka) / len(ka)
        acc_b = sum(lenient(b[k]["output"], b[k]["gold"]) for k in kb) / len(kb)
        cond[c] = {"calls_main": len(ka), "calls_rerun": len(kb), "acc_main": acc_a, "acc_rerun": acc_b,
                   "diff_points": 100 * (acc_b - acc_a)}
    an = {t: json.load(open(os.path.join(PKG, "results", f"analysis-{t}.json"))) for t in ("a2-main", "a2-rerun")}
    ends = {t: {k: an[t]["contrasts"][k] for k in ("removal", "insertion")} for t in an}
    within = (len(keys) == len(both) == 1980
              and all(abs(v["diff_points"]) <= 2 for v in cond.values())
              and all(abs(100 * (ends["a2-rerun"][k]["point"] - ends["a2-main"][k]["point"])) <= 2 for k in ("removal", "insertion"))
              and an["a2-rerun"]["verdict"] == an["a2-main"]["verdict"])
    rec = {"command": "fresh venv /tmp/s280-a2rerun/.venv from environment/uv.lock (uv sync --frozen --no-cache), "
                      "scripts/run_a2.py --out a2-rerun through prt heavy, then scripts/analyze_a2.py --out a2-rerun; venv deleted after",
           "server": "the shared Ollama 0.32.1 server at 127.0.0.1:11434 (not restarted), model digest prefix 845dbda0ea48",
           "calls": len(keys), "in_both": len(both), "identical_outputs": same_out, "identical_prompts_and_seeds": same_prompt,
           "conditions": cond, "endpoints_main": ends["a2-main"], "endpoints_rerun": ends["a2-rerun"],
           "reading_main": an["a2-main"]["verdict"], "reading_rerun": an["a2-rerun"]["verdict"],
           "tolerance": "each condition within 2 points, R and I within 2 points, reading unchanged (AMENDMENT-2.md)",
           "matched": within,
           "note": "every call has a fixed seed, so identical outputs show that the pipeline replays; this is not a measure of sampling noise"}
    with open(out_path, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("calls", "identical_outputs", "identical_prompts_and_seeds", "matched")}))


if __name__ == "__main__":
    main()
