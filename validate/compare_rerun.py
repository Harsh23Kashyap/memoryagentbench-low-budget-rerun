"""Compare the clean rerun with the sealed main run under the PROTOCOL.md rerun tolerance.

Tolerance (PROTOCOL.md, Rerun tolerance): each arm's pooled lenient accuracy within 2 points,
the primary gap within 2 points, the primary verdict unchanged. Reads raw progress files and both
validation records; imports no package code. Writes results/rerun.json (refuses to overwrite).
"""
import hashlib
import json
import os


import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARMS = [("banking77", "lc"), ("banking77", "bm25"), ("clinc150", "lc"), ("clinc150", "bm25")]
TOL = 0.02


def load(tag, ds, arm):
    path = os.path.join(PKG, "results", "runs", f"{tag}-{ds}-{arm}-low", "progress.jsonl")
    with open(path, "rb") as f:
        raw = f.read()
    recs = {(r["qi"], r["repeat"]): r for r in map(json.loads, raw.decode().splitlines())}
    return recs, hashlib.sha256(raw).hexdigest()


def per_q(recs):
    acc = {}
    for (qi, _), r in recs.items():
        if r["error"] is None:
            acc.setdefault(qi, []).append(bool(r["lenient_em"]))
    return {q: float(np.mean(v)) for q, v in acc.items()}


def main():
    out_path = os.path.join(PKG, "results", "rerun.json")
    if os.path.exists(out_path):
        raise SystemExit("results/rerun.json exists; the first rerun record is never edited")
    vals = {t: json.load(open(os.path.join(PKG, "results", f"{t}-validation.json"))) for t in ("main", "rerun")}
    arms, diffs, inputs = {}, [], {}
    gaps = {"main": [], "rerun": []}
    for ds, arm in ARMS:
        m, hm = load("main", ds, arm)
        r, hr = load("rerun", ds, arm)
        inputs[f"results/runs/main-{ds}-{arm}-low/progress.jsonl"] = hm
        inputs[f"results/runs/rerun-{ds}-{arm}-low/progress.jsonl"] = hr
        keys = sorted(set(m) & set(r))
        same_out = sum(m[k]["output"] == r[k]["output"] for k in keys)
        same_ok = sum(m[k]["lenient_em"] == r[k]["lenient_em"] for k in keys)
        same_prompt = sum(m[k]["prompt_sha256"] == r[k]["prompt_sha256"] for k in keys)
        am, ar = float(np.mean(list(per_q(m).values()))), float(np.mean(list(per_q(r).values())))
        arms[f"{ds}/{arm}"] = {"calls_main": len(m), "calls_rerun": len(r), "same_keys": len(keys),
                               "identical_prompts": same_prompt, "identical_outputs": same_out,
                               "identical_correctness": same_ok, "acc_main": am, "acc_rerun": ar,
                               "abs_diff": abs(am - ar), "within_tolerance": abs(am - ar) <= TOL + 1e-12}
        if not arms[f"{ds}/{arm}"]["within_tolerance"]:
            diffs.append(f"{ds}/{arm} accuracy {am:.4f} vs {ar:.4f}")
        if same_prompt != len(keys) or len(m) != len(r):
            diffs.append(f"{ds}/{arm}: {len(keys) - same_prompt} prompts differ, calls {len(m)} vs {len(r)}")
    pm, pr = vals["main"]["recomputed"]["primary"], vals["rerun"]["recomputed"]["primary"]
    primary = {"main": pm, "rerun": pr, "abs_diff": abs(pm["point"] - pr["point"]),
               "within_tolerance": abs(pm["point"] - pr["point"]) <= TOL + 1e-12,
               "verdict_unchanged": pm["verdict"] == pr["verdict"]}
    if not primary["within_tolerance"]:
        diffs.append(f"primary gap {pm['point']:.4f} vs {pr['point']:.4f}")
    if not primary["verdict_unchanged"]:
        diffs.append(f"primary verdict {pm['verdict']} vs {pr['verdict']}")
    if not vals["rerun"]["passed"]:
        diffs.append("rerun validation record did not pass")
    sec = {}
    for ds in ("banking77", "clinc150"):
        a, b = vals["main"]["recomputed"]["datasets"][ds], vals["rerun"]["recomputed"]["datasets"][ds]
        sec[ds] = {k: [a[k]["point"] if isinstance(a[k], dict) else a[k], b[k]["point"] if isinstance(b[k], dict) else b[k]]
                   for k in ("gap", "concordant", "discordant_aligned", "flip_share_lc", "flip_share_bm25")}
    mm, mr = vals["main"]["recomputed"]["mechanism"], vals["rerun"]["recomputed"]["mechanism"]
    sec["mechanism"] = {k: {"main": mm[k], "rerun": mr[k]} for k in ("concordant", "discordant_aligned")}
    sec["mechanism"]["concordant_verdict"] = [mm["concordant_verdict"], mr["concordant_verdict"]]
    rec = {"label": "clean rerun",
           "environment": ("fresh venv environment/.venv-rerun from uv.lock with uv sync --frozen --no-cache; "
                           "empty TIKTOKEN_CACHE_DIR (encoding downloaded again); separate PYTHONPYCACHEPREFIX and "
                           "PYTHONDONTWRITEBYTECODE=1; env -i with no credentials; newly started Ollama 0.32.1 server "
                           "on 127.0.0.1:11434 with the model loaded cold; new run directories rerun-*"),
           "commands": ["sh scripts/rerun_clean.sh",
                        "environment/.venv-rerun/bin/python -B validate/validate_ttl.py rerun rerun",
                        "environment/.venv-rerun/bin/python -B validate/compare_rerun.py"],
           "inputs": inputs,
           "compared": ["per-arm pooled lenient accuracy (4 arms)", "recomputed.primary.point", "recomputed.primary.verdict",
                        "prompt_sha256 per call", "rerun validation passed"],
           "excluded_fields": ["timings (seconds, total_ms, prompt_eval_ms)", "started and finished times"],
           "tolerances": {"arm_accuracy_abs": TOL, "primary_gap_abs": TOL, "primary_verdict": "unchanged",
                          "prompts": "identical"},
           "matched": not diffs, "differences": diffs,
           "arms": arms, "primary": primary, "secondary_reported_not_gated": sec}
    with open(out_path, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"matched": rec["matched"], "differences": diffs, "primary": primary,
                      "arms": {k: (v["acc_main"], v["acc_rerun"], v["identical_outputs"]) for k, v in arms.items()}}, indent=1))


if __name__ == "__main__":
    main()
