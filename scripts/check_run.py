"""Failure-handling checks from PROTOCOL.md for one set of sealed runs (written after the run, not sealed).

Usage: check_run.py --tag main
Checks per arm: call count against receipts, call error share (fail above 2%), parse rate of the lenient
label parser (format failure below 90%), seed uniqueness, model digest and Ollama version.
Writes results/<tag>-checks.json and refuses to overwrite it.
"""
import argparse
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")

import mab_ttl as m  # noqa: E402
from prt import integrity  # noqa: E402


def check(run_dir):
    man = json.load(open(os.path.join(run_dir, "manifest.json")))
    recs = [json.loads(line) for line in open(os.path.join(run_dir, "progress.jsonl"))]
    ok = [r for r in recs if r["error"] is None]
    parsed = sum(m.label_parse(r["output"]) is not None for r in ok)
    n = len(recs)
    out = {"calls": n, "receipts": len(os.listdir(os.path.join(run_dir, "receipts"))),
           "done": os.path.exists(os.path.join(run_dir, "done.json")),
           "errors": n - len(ok), "error_share": (n - len(ok)) / n if n else None,
           "parse_rate": parsed / len(ok) if ok else None,
           "seeds_unique": len({r["seed"] for r in recs}) == n,
           "model_digest": man["model_digest"], "ollama_version": man["ollama_version"], "started": man["started"]}
    out["passed"] = (out["done"] and out["receipts"] == n and out["error_share"] <= 0.02
                     and out["parse_rate"] >= 0.90 and out["seeds_unique"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    a = ap.parse_args(argv)
    dirs = sorted(glob.glob(os.path.join(PKG, "results", "runs", f"{a.tag}-*")))
    res = {os.path.relpath(d, PKG): check(d) for d in dirs}
    res = {"tag": a.tag, "seal_changes": integrity.check_seal(PKG), "arms": res,
           "all_passed": bool(res) and all(v["passed"] for v in res.values())}
    with integrity.open_new(os.path.join(PKG, "results", f"{a.tag}-checks.json")) as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
