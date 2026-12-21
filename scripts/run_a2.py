"""Amendment 2 runner: the within-question intervention on the edited prompts of results/prepared/a2-edits.json.

Same backbone, server and sampling as scripts/run_arm_a1.py (qwen2.5:7b-instruct-q4_K_M, digest prefix 845dbda0ea48,
num_ctx 8192, keep_alive 5m, temperature 0.7, num_predict 20, seed 1000 x (repeat + 1) + question index).
Checks results/freeze.json, freeze-a1.json and freeze-a2.json, and each prompt's sha256 against the edits file.
One gzip receipt per call, JSONL progress. Resumable (AMENDMENT-2.md, Failure handling): with --resume an
unfinished directory (no done.json) is continued; calls with a successful record are skipped, nothing is rewritten,
and a receipt that already exists for a call without a progress record is kept and the new one gets a .retryN name.
Stops without done.json after 3 consecutive connection failures, so the run can be resumed.
Usage: run_a2.py --edits results/prepared/a2-edits.json --out a2-main --repeats 5 [--dev] [--resume]
"""
import argparse
import gzip
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")

import mab_ttl as m  # noqa: E402
from prt import integrity  # noqa: E402

MODEL = "qwen2.5:7b-instruct-q4_K_M"
MODEL_DIGEST_PREFIX = "845dbda0ea48"
HOST = "http://127.0.0.1:11434"
NUM_CTX = 8192
KEEP_ALIVE = "5m"
SEALS = ("results/freeze.json", "results/freeze-a1.json", "results/freeze-a2.json")


def chat(system, prompt, seed, timeout=1800):
    body = {"model": MODEL, "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            "stream": False, "keep_alive": KEEP_ALIVE,
            "options": {"temperature": 0.7, "seed": seed, "num_predict": 20, "num_ctx": NUM_CTX}}
    req = urllib.request.Request(HOST + "/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return body, json.loads(resp.read())


def get(path):
    with urllib.request.urlopen(HOST + path, timeout=30) as resp:
        return json.loads(resp.read())


def gz_write_new(path, obj):
    with integrity.open_new(path, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(json.dumps(obj).encode())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--edits", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, required=True)
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args(argv)

    for s in SEALS:
        if not os.path.exists(os.path.join(PKG, s)):
            raise SystemExit(f"no seal: {s} is missing")
    changed = [c for s in SEALS for c in integrity.check_seal(PKG, s)]
    if changed:
        raise SystemExit("seal broken: " + "; ".join(changed))
    out = os.path.join(PKG, "results", "dev" if a.dev else "runs", a.out)
    if a.resume:
        if not os.path.isdir(out):
            raise SystemExit(f"--resume: {out} does not exist")
        if os.path.exists(os.path.join(out, "done.json")):
            raise SystemExit(f"--resume: {out} is finished (done.json)")
    else:
        os.makedirs(out, exist_ok=False)
    os.makedirs(os.path.join(out, "receipts"), exist_ok=True)

    digest = next((t["digest"] for t in get("/api/tags").get("models", []) if t["name"] == MODEL), None)
    if not digest or not digest.startswith(MODEL_DIGEST_PREFIX):
        raise SystemExit(f"model digest {digest} does not match the pinned {MODEL_DIGEST_PREFIX}")
    edits = json.load(open(os.path.join(PKG, a.edits)))
    session = {"args": vars(a), "model": MODEL, "model_digest": digest, "ollama_version": get("/api/version").get("version"),
               "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "num_ctx": NUM_CTX, "keep_alive": KEEP_ALIVE,
               "temperature": 0.7, "num_predict": 20, "amendment": "AMENDMENT-2.md",
               "edits_sha256": integrity.sha256_file(os.path.join(PKG, a.edits)),
               "src_sha256": {p: integrity.sha256_file(os.path.join(PKG, p)) for p in ("src/mab_ttl.py", "scripts/run_a2.py")}}
    k = 0
    while True:
        name = "manifest.json" if k == 0 else f"manifest.resume{k}.json"
        if not os.path.exists(os.path.join(out, name)):
            break
        k += 1
    if k and not a.resume:
        raise SystemExit("unexpected existing manifest")
    with integrity.open_new(os.path.join(out, name), "x") as f:
        json.dump(session, f, indent=1)

    progress = os.path.join(out, "progress.jsonl")
    done = set()
    if os.path.exists(progress):
        with open(progress) as f:
            for line in f:
                r = json.loads(line)
                if r["error"] is None:
                    done.add((r["dataset"], r["qi"], r["condition"], r["repeat"]))
    fails, calls = 0, 0
    for row in edits["questions"]:
        ds, qi, gold = row["dataset"], row["qi"], [row["gold"]]
        for cond in edits["conditions"]:
            c = row["conditions"][cond]
            if not c["available"]:
                continue
            ppath = os.path.join(PKG, "results", "prepared", "a2-prompts", f"{c['prompt_sha256']}.json.gz")
            with gzip.open(ppath) as gz:
                pr = json.loads(gz.read())
            if hashlib.sha256(pr["user"].encode()).hexdigest() != c["prompt_sha256"]:
                raise SystemExit(f"prompt hash mismatch for {ds} q{qi} {cond}")
            for r in range(a.repeats):
                key = (ds, qi, cond, r)
                if key in done:
                    continue
                seed = 1000 * (r + 1) + qi
                t0 = time.time()
                conn_fail = False
                try:
                    body, resp = chat(pr["system"], pr["user"], seed)
                    error = None
                except Exception as exc:  # kept as a failed record, never retried silently
                    body, resp, error = None, {}, repr(exc)
                    conn_fail = isinstance(exc, (urllib.error.URLError, ConnectionError)) and not isinstance(exc, urllib.error.HTTPError)
                secs = round(time.time() - t0, 3)
                output = (resp.get("message") or {}).get("content", "")
                parsed = m.label_parse(output) if error is None else None
                rec = {"dataset": ds, "qi": qi, "condition": cond, "arm": c["arm"], "repeat": r, "seed": seed,
                       "gold": gold, "old_label": c["old_label"], "new_label": c["new_label"], "decoy": row["decoy"],
                       "prompt_sha256": c["prompt_sha256"], "output": output, "parsed": parsed,
                       "lenient_em": m.lenient_em(output, gold) if error is None else None,
                       "strict_em": m.strict_em(output, gold) if error is None else None,
                       "prompt_eval_count": resp.get("prompt_eval_count"), "eval_count": resp.get("eval_count"),
                       "total_ms": (resp.get("total_duration") or 0) / 1e6, "seconds": secs, "error": error}
                base = f"{ds}_q{qi:03d}_{cond}_r{r}"
                rpath = os.path.join(out, "receipts", f"{base}.json.gz")
                n = 1
                while os.path.exists(rpath):
                    rpath = os.path.join(out, "receipts", f"{base}.retry{n}.json.gz")
                    n += 1
                gz_write_new(rpath, {"request_options": (body or {}).get("options"), "model": MODEL,
                                     "prompt_sha256": c["prompt_sha256"], "response": resp, "error": error, "seconds": secs})
                integrity.append_progress(progress, rec)
                calls += 1
                fails = fails + 1 if conn_fail else 0
                if fails >= 3:
                    print(f"stopping after 3 consecutive connection failures; resume with --resume ({calls} calls this session)")
                    sys.exit(3)
    with integrity.open_new(os.path.join(out, "done.json"), "x") as f:
        json.dump({"finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "calls_this_session": calls}, f)
    print(out, calls)


if __name__ == "__main__":
    main()
