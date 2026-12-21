"""Run one agent arm (long context or BM25) at one budget over a question range, with repeats.

Sealed runs write under results/runs/ and refuse to start unless results/freeze.json is intact.
Development runs (--dev) write under results/dev/ and are listed in results/exposure-ledger.md.
Any existing output directory is refused, so first results are never overwritten.
"""
import argparse
import gzip
import hashlib
import json
import os
import sys
import time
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


def parse_range(text):
    lo, hi = (int(x) for x in text.split("-"))
    return list(range(lo, hi + 1))


def seed_for(qi, r):
    return 1000 * (r + 1) + qi


def model_digest():
    with urllib.request.urlopen(HOST + "/api/tags", timeout=30) as resp:
        tags = json.loads(resp.read())
    for t in tags.get("models", []):
        if t["name"] == MODEL:
            return t["digest"]
    raise SystemExit(f"model {MODEL} not available in Ollama")


def ollama_version():
    with urllib.request.urlopen(HOST + "/api/version", timeout=30) as resp:
        return json.loads(resp.read()).get("version")


def gz_write_new(path, obj):
    with integrity.open_new(path, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
        gz.write(json.dumps(obj).encode())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", required=True, choices=sorted(m.SOURCES))
    ap.add_argument("--arm", required=True, choices=["lc", "bm25"])
    ap.add_argument("--budget", required=True, choices=sorted(m.BUDGETS))
    ap.add_argument("--qi", required=True, help="inclusive question index range, for example 20-99")
    ap.add_argument("--repeats", type=int, required=True)
    ap.add_argument("--out", required=True, help="output directory name under results/runs or results/dev")
    ap.add_argument("--dev", action="store_true")
    a = ap.parse_args(argv)

    if a.dev:
        out = os.path.join(PKG, "results", "dev", a.out)
    else:
        seal = os.path.join(PKG, "results", "freeze.json")
        if not os.path.exists(seal):
            raise SystemExit("no seal: results/freeze.json is missing; sealed runs need it")
        changed = integrity.check_seal(PKG)
        if changed:
            raise SystemExit("seal broken: " + "; ".join(changed))
        out = os.path.join(PKG, "results", "runs", a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    os.makedirs(out, exist_ok=False)

    if integrity.sha256_file(m.TTL_PARQUET) != m.TTL_SHA256:
        raise SystemExit("Test_Time_Learning parquet hash mismatch")
    digest = model_digest()
    if not digest.startswith(MODEL_DIGEST_PREFIX):
        raise SystemExit(f"model digest {digest} does not match the pinned {MODEL_DIGEST_PREFIX}")

    context, questions, answers = m.load_ttl(a.dataset)
    chunks = m.chunk_text_into_sentences(context)
    wrapped = [m.wrap(c) for c in chunks]
    cfg = m.BUDGETS[a.budget]
    lc_ctx = m.lc_context(chunks, cfg["lc_tokens"]) if a.arm == "lc" else None
    index = m.BM25Index(wrapped) if a.arm == "bm25" else None
    qis = parse_range(a.qi)

    manifest = {"args": vars(a), "model": MODEL, "model_digest": digest, "ollama_version": ollama_version(),
                "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "n_chunks": len(chunks),
                "src_sha256": {p: integrity.sha256_file(os.path.join(PKG, p)) for p in ("src/mab_ttl.py", "scripts/run_arm.py")},
                "data_sha256": m.TTL_SHA256, "temperature": 0.7, "num_predict": 20, "num_ctx": 32768}
    with integrity.open_new(os.path.join(out, "manifest.json"), "x") as f:
        json.dump(manifest, f, indent=1)

    progress = os.path.join(out, "progress.jsonl")
    prompts_dir = os.path.join(out, "prompts")
    os.makedirs(prompts_dir, exist_ok=True)
    seen_prompts = set()
    for qi in qis:
        q, gold = questions[qi], answers[qi]
        if a.arm == "lc":
            prompt = m.lc_prompt(lc_ctx, q)
            picked = None
        else:
            _, message = m.rag_prompt([], q)
            picked, _ = index.top(message, cfg["bm25_k"])
            prompt, _ = m.rag_prompt([wrapped[i] for i in picked], q)
        psha = hashlib.sha256(prompt.encode()).hexdigest()
        if psha not in seen_prompts:
            gz_write_new(os.path.join(prompts_dir, f"{psha}.json.gz"), {"system": m.SYSTEM_MESSAGE, "user": prompt})
            seen_prompts.add(psha)
        for r in range(a.repeats):
            seed = seed_for(qi, r)
            t0 = time.time()
            try:
                body, resp = m.ollama_chat(MODEL, prompt, seed)
                error = None
            except Exception as exc:  # kept as a failed record, never retried silently
                body, resp, error = None, {}, repr(exc)
            secs = round(time.time() - t0, 3)
            output = (resp.get("message") or {}).get("content", "")
            rec = {"qi": qi, "repeat": r, "seed": seed, "gold": gold, "bm25_idx": picked, "prompt_sha256": psha,
                   "output": output, "strict_em": m.strict_em(output, gold) if error is None else None,
                   "lenient_em": m.lenient_em(output, gold) if error is None else None,
                   "prompt_eval_count": resp.get("prompt_eval_count"), "eval_count": resp.get("eval_count"),
                   "prompt_eval_ms": (resp.get("prompt_eval_duration") or 0) / 1e6,
                   "total_ms": (resp.get("total_duration") or 0) / 1e6, "seconds": secs, "error": error}
            receipt = {"request_options": (body or {}).get("options"), "model": MODEL, "prompt_sha256": psha,
                       "response": resp, "error": error, "seconds": secs}
            gz_write_new(os.path.join(out, "receipts", f"q{qi:03d}_r{r}.json.gz"), receipt)
            integrity.append_progress(progress, rec)
    with integrity.open_new(os.path.join(out, "done.json"), "x") as f:
        json.dump({"finished": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "calls": len(qis) * a.repeats}, f)
    print(out)


if __name__ == "__main__":
    main()
