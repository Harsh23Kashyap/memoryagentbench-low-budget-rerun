"""Compare the amendment 1 clean rerun with the main amendment run, output by output (AMENDMENT-1.md tolerance).

Reads results/runs/main-a1-*-low and rerun-a1-*-low progress files and both analysis files; imports no package code.
Writes results/rerun-a1.json (refuses to overwrite).
"""
import json
import os

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS = ("nlu", "trec_coarse", "trec_fine")


def recs(tag, ds, arm):
    with open(os.path.join(PKG, "results", "runs", f"{tag}-{ds}-{arm}-low", "progress.jsonl")) as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    out_path = os.path.join(PKG, "results", "rerun-a1.json")
    if os.path.exists(out_path):
        raise SystemExit("results/rerun-a1.json exists")
    arms, same_out, same_prompt, same_flag, total = {}, 0, 0, 0, 0
    for ds in SETS:
        for arm in ("lc", "bm25"):
            a, b = recs("main-a1", ds, arm), recs("rerun-a1", ds, arm)
            ka = {(r["qi"], r["repeat"]): r for r in a}
            kb = {(r["qi"], r["repeat"]): r for r in b}
            keys = sorted(set(ka) | set(kb))
            both = [k for k in keys if k in ka and k in kb]
            total += len(keys)
            same_out += sum(ka[k]["output"] == kb[k]["output"] for k in both)
            same_prompt += sum(ka[k]["prompt_sha256"] == kb[k]["prompt_sha256"] for k in both)
            same_flag += sum(ka[k]["lenient_em"] == kb[k]["lenient_em"] for k in both)
            acc = lambda rs: sum(bool(r["lenient_em"]) for r in rs) / len(rs)
            arms[f"{ds}/{arm}"] = {"calls_main": len(a), "calls_rerun": len(b), "acc_main": acc(a), "acc_rerun": acc(b),
                                   "diff_points": 100 * (acc(b) - acc(a))}
    an = {t: json.load(open(os.path.join(PKG, "results", f"analysis-{t}-pooled.json"))) for t in ("main-a1", "rerun-a1")}
    gap = {t: an[t]["primary"] for t in an}
    within = (all(abs(v["diff_points"]) <= 2 for v in arms.values())
              and abs(100 * (gap["rerun-a1"]["point"] - gap["main-a1"]["point"])) <= 2
              and gap["rerun-a1"]["verdict"] == gap["main-a1"]["verdict"])
    rec = {"command": "sh scripts/rerun_clean_a1.sh (env -i, fresh environment/.venv-a1rerun from uv.lock with uv sync --frozen --no-cache, empty TIKTOKEN_CACHE_DIR in private/rerun-fresh-a1)",
           "server": "the shared Ollama 0.32.1 server at 127.0.0.1:11434 (not restarted), model digest prefix 845dbda0ea48",
           "calls": total, "identical_outputs": same_out, "identical_prompts": same_prompt, "identical_lenient_flags": same_flag,
           "arms": arms, "primary_main": gap["main-a1"], "primary_rerun": gap["rerun-a1"],
           "tolerance": "each arm within 2 points, pooled gap within 2 points, verdict unchanged (PROTOCOL.md, AMENDMENT-1.md)",
           "matched": within,
           "note": "every call has a fixed seed, so identical outputs show that the pipeline replays; the repeat flip shares measure sampling noise"}
    with open(out_path, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({k: rec[k] for k in ("calls", "identical_outputs", "identical_prompts", "identical_lenient_flags", "matched")}))


if __name__ == "__main__":
    main()
