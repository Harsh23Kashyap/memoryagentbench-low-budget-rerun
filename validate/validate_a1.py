"""Second implementation for AMENDMENT-1.md: all five Test-Time Learning sets, 480 questions.

Adapted from validate/validate_ttl.py (same author, written without the producer's code). Works from raw
run outputs (progress.jsonl, receipts, prompt files, manifests), the sealed prepared inputs of both seals,
the dataset parquet, results/a1-window-check.json and AMENDMENT-1.md. It imports no package code.

Usage: validate_a1.py <base tag> <a1 tag>
  BANKING77 and CLINC150 runs are read from results/runs/<base tag>-*-low (num_ctx 32768, run_arm.py),
  NLU, TREC Coarse and TREC Fine from results/runs/<a1 tag>-*-low (num_ctx 8192, run_arm_a1.py).
  Checks results/analysis-<a1 tag>-pooled.json and -new.json. Writes results/<a1 tag>-validation.json.
"""
import copy
import gzip
import hashlib
import json
import os
import re
import string
import sys

import numpy as np
import pandas as pd

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARQUET = ("../../cache/datasets/"
           "ai-hyz-MemoryAgentBench-7ea0669/Test_Time_Learning-00000-of-00001.parquet")

# Fixed by PROTOCOL.md
DATA_SHA256 = "5338753be48f925d03318eed66117286e3489025fabe050a547bd086cd7d79c0"
MODEL = "qwen2.5:7b-instruct-q4_K_M"
DIGEST_PREFIX = "845dbda0ea48"
OLLAMA_VERSION = "0.32.1"
OPTIONS = {"temperature": 0.7, "num_predict": 20, "num_ctx": 32768}
NEW = ("nlu", "trec_coarse", "trec_fine")
NUM_CTX = {"banking77": 32768, "clinc150": 32768, "nlu": 8192, "trec_coarse": 8192, "trec_fine": 8192}
RUNNER = {"banking77": "scripts/run_arm.py", "clinc150": "scripts/run_arm.py", "nlu": "scripts/run_arm_a1.py", "trec_coarse": "scripts/run_arm_a1.py", "trec_fine": "scripts/run_arm_a1.py"}
TAGS = {}
REPEATS = 5
COHORT = {"banking77": list(range(20, 100)), "clinc150": list(range(0, 100)), "nlu": list(range(0, 100)), "trec_coarse": list(range(0, 100)), "trec_fine": list(range(0, 100))}
ROWS = {"banking77": "icl_banking77_5900shot_balance", "clinc150": "icl_clinic150_7050shot_balance", "nlu": "icl_nlu_8296shot_balance", "trec_coarse": "icl_trec_coarse_6600shot_balance", "trec_fine": "icl_trec_fine_6400shot_balance"}
SYSTEM = "You are a helpful assistant that can read the context and memorize it for future retrieval."
MARGIN = 0.05
B = 10000
BOOT_SEED = 20261209
PROMPT_TOKENS = {"banking77": (4143, 4182), "clinc150": (4139, 4036), "nlu": (4138, 4089), "trec_coarse": (4139, 4170), "trec_fine": (4139, 4185)}  # (lc, bm25) cohort means from the sealed prepared inputs
DISCORDANT = {"banking77": 34, "clinc150": 35, "nlu": 24, "trec_coarse": 35, "trec_fine": 40}  # PROTOCOL.md and AMENDMENT-1.md
PAPER_GAP = 0.09
WRAP_RE = re.compile(r"\s*<Assistant> I have learned the examples.*?The following context is the examples I have learned:\s*", re.S)
CI_TOL = 0.01


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    with open(path, "rb") as f:
        return f.read()


def load_state(base, tag):
    """All raw bytes the checks need, keyed by package-relative path."""
    files = {}
    arms = {}
    for ds in COHORT:
        TAGS[ds] = tag if ds in NEW else base
        for arm in ("lc", "bm25"):
            rd = f"results/runs/{TAGS[ds]}-{ds}-{arm}-low"
            arms[(ds, arm)] = rd
            for name in ("manifest.json", "done.json", "progress.jsonl"):
                files[f"{rd}/{name}"] = read(os.path.join(PKG, rd, name))
            for sub in ("receipts", "prompts"):
                d = os.path.join(PKG, rd, sub)
                for n in sorted(os.listdir(d)):
                    files[f"{rd}/{sub}/{n}"] = gzip.decompress(read(os.path.join(d, n)))
    for p in ("results/freeze.json", "results/freeze-a1.json", f"results/analysis-{tag}-pooled.json",
              f"results/analysis-{tag}-new.json", "results/a1-window-check.json"):
        files[p] = read(os.path.join(PKG, p))
    for sp in ("results/freeze.json", "results/freeze-a1.json"):
        for p in json.loads(files[sp])["files"]:
            files[p] = read(os.path.join(PKG, p))
    df = pd.read_parquet(PARQUET)
    parquet = {}
    for ds, row in ROWS.items():
        r = df[df["metadata"].apply(lambda m: m["source"]) == row].iloc[0]
        parquet[ds] = {"questions": [str(q) for q in r["questions"]],
                       "answers": [[str(a) for a in ans] for ans in r["answers"]],
                       "context": str(r["context"])}
    return {"tag": f"{tag}-pooled", "a1": tag, "files": files, "arms": arms, "parquet": parquet,
            "parquet_sha256": sha(read(PARQUET))}


# Metric definitions: lenient from PROTOCOL.md; strict and SubEM from the upstream scorer
# (utils/eval_other_utils.py at the pinned commit), restated here.
def lenient(output, gold):
    lines = output.strip().splitlines()
    first = lines[0].strip() if lines else ""
    m = re.fullmatch(r"(?i)(?:label\s*:\s*)?(\d+)\.?", first)
    return bool(m) and m.group(1) in gold, bool(m)


def lenient_sealed(output, gold):
    """The sealed parser's rule restated (prefix match on the first line), for the --sealed-parse run."""
    first = (output or "").strip().split("\n", 1)[0]
    m = re.match(r"\s*(?:label\s*:?\s*)?(\d+)\b", first, flags=re.IGNORECASE)
    return bool(m) and m.group(1) in gold, bool(m)


def norm(text):
    text = "".join(c for c in text.lower() if c not in string.punctuation)
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def upstream_parse(text, prefix="Answer:"):
    for pat in (re.compile(f"(?:{prefix})(.*)(?:\n|$)", flags=re.IGNORECASE), re.compile(r"(?:^)(.*)(?:\n|$)")):
        m = pat.search(text)
        if m:
            return re.sub(f"^{re.escape(prefix)}", "", m[1].strip(), flags=re.IGNORECASE).strip()
    return None


def strict(output, gold):
    p = upstream_parse(output)
    return max(norm(p) == norm(g) for g in gold)


def subem(output, gold):
    p = upstream_parse(output)
    return max(norm(g) in norm(p) for g in gold)


def boot(strata, seed=BOOT_SEED, b=B):
    rng = np.random.default_rng(seed)
    arrs = [np.asarray(s, float) for s in strata if len(s)]
    n = sum(len(a) for a in arrs)
    point = sum(a.sum() for a in arrs) / n
    stats = np.zeros(b)
    for a in arrs:
        idx = rng.integers(0, len(a), size=(b, len(a)))
        stats += a[idx].sum(axis=1)
    stats /= n
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return {"point": float(point), "ci95": [float(lo), float(hi)], "n": int(n)}


def verdict(ci):
    lo, hi = round(ci[0], 9), round(ci[1], 9)
    if lo >= -MARGIN and hi <= MARGIN:
        return "tie"
    if lo > 0:
        return "bm25 better"
    if hi < 0:
        return "long context better"
    return "inconclusive"


def nearest_label(visible, question):
    """Word-set Jaccard nearest visible example; returns its label or None. Informational only."""
    words = lambda t: set(re.findall(r"\w+", t.lower()))
    qw = words(question)
    best, lab = -1.0, None
    for m in re.finditer(r"(.+?)\s*label: (\d+)", visible, flags=re.S):
        text = m.group(1).split("\n\n")[-1]
        ew = words(text)
        if not ew:
            continue
        j = len(qw & ew) / len(qw | ew)
        if j > best:
            best, lab = j, m.group(2)
    return lab


def validate(state):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    f = state["files"]
    seal = json.loads(f["results/freeze.json"])
    seal_a1 = json.loads(f["results/freeze-a1.json"])
    for name, sl in (("results/freeze.json", seal), ("results/freeze-a1.json", seal_a1)):
        bad = [p for p, h in sl["files"].items() if sha(f[p]) != h]
        check(f"seal: every sealed file matches {name}", not bad, f"{len(sl['files'])} files, changed: {bad}")
    seal = {"files": {**seal["files"], **seal_a1["files"]}}
    wc = json.loads(f["results/a1-window-check.json"])
    check("window check (AMENDMENT-1.md item 4): 120 of 120 development outputs identical at num_ctx 8192, so A1-pooled is primary",
          wc["identical_of_120"] == 120 and wc["passed"] is True and wc["primary"] == "A1-pooled", str(wc["identical_of_120"]))
    check("dataset parquet sha256 equals PROTOCOL.md", state["parquet_sha256"] == DATA_SHA256, state["parquet_sha256"])

    prepared = {ds: json.loads(f[f"results/prepared/{ds}.json"]) for ds in COHORT}
    per_q = {}  # (ds, arm) -> {qi: [lenient bools]}
    strict_q, subem_q = {}, {}
    totals = {"calls": 0, "errors": 0, "parsed": 0, "strict_true": 0, "subem_true": 0, "rescore_mismatch": 0}
    nn_agree = {"agree": 0, "n": 0}
    for (ds, arm), rd in state["arms"].items():
        key = f"{ds}/{arm}"
        man = json.loads(f[f"{rd}/manifest.json"])
        done = json.loads(f[f"{rd}/done.json"])
        recs = [json.loads(line) for line in f[f"{rd}/progress.jsonl"].decode().splitlines() if line.strip()]
        a = man["args"]
        check(f"{key}: manifest arguments", a["dataset"] == ds and a["arm"] == arm and a["budget"] == "low"
              and a["repeats"] == REPEATS and not a["dev"]
              and a["qi"] == f"{COHORT[ds][0]}-{COHORT[ds][-1]}", json.dumps(a))
        check(f"{key}: model, digest, server, data pins", man["model"] == MODEL and man["model_digest"].startswith(DIGEST_PREFIX)
              and man["ollama_version"] == OLLAMA_VERSION and man["data_sha256"] == DATA_SHA256
              and all(man[k] == v for k, v in {**OPTIONS, "num_ctx": NUM_CTX[ds]}.items()), f"{man['model_digest'][:12]} {man['ollama_version']}")
        check(f"{key}: code hashes in manifest equal the seal",
              all(man["src_sha256"].get(p) == seal["files"][p] for p in ("src/mab_ttl.py", RUNNER[ds])))
        expected = [(q, r) for q in COHORT[ds] for r in range(REPEATS)]
        got = [(r["qi"], r["repeat"]) for r in recs]
        check(f"{key}: membership is exactly the cohort x {REPEATS} repeats", sorted(got) == expected and len(set(got)) == len(got),
              f"{len(got)} records, expected {len(expected)}")
        check(f"{key}: records in run order", got == expected)
        check(f"{key}: done.json call count", done["calls"] == len(expected) == len(recs), str(done["calls"]))
        seeds = [r["seed"] for r in recs]
        check(f"{key}: seed rule 1000 x (repeat + 1) + qi and unique",
              all(r["seed"] == 1000 * (r["repeat"] + 1) + r["qi"] for r in recs) and len(set(seeds)) == len(seeds))
        rnames = {p.split("/")[-1] for p in f if p.startswith(f"{rd}/receipts/")}
        check(f"{key}: one receipt per call, no extras", rnames == {f"q{q:03d}_r{r}.json.gz" for q, r in expected}, f"{len(rnames)} receipts")
        pnames = {p.split("/")[-1][:-8] for p in f if p.startswith(f"{rd}/prompts/")}
        prompts = {}
        for h in pnames:
            prompts[h] = json.loads(f[f"{rd}/prompts/{h}.json.gz"])
        check(f"{key}: prompt file names are sha256 of the user prompt",
              all(sha(p["user"].encode()) == h for h, p in prompts.items()) and all(p["system"] == SYSTEM for p in prompts.values()),
              f"{len(prompts)} prompt files")
        check(f"{key}: every record's prompt file exists and every file is used",
              {r["prompt_sha256"] for r in recs} == set(prompts))
        rec_bad, gold_bad, q_bad, rep_bad = [], [], [], []
        by_q = {}
        for r in recs:
            by_q.setdefault(r["qi"], set()).add(r["prompt_sha256"])
            rp = f.get(f"{rd}/receipts/q{r['qi']:03d}_r{r['repeat']}.json.gz")
            rc = json.loads(rp) if rp else {}
            resp = rc.get("response") or {}
            opts = rc.get("request_options") or {}
            if not (rc.get("prompt_sha256") == r["prompt_sha256"] and (resp.get("message") or {}).get("content") == r["output"]
                    and opts.get("seed") == r["seed"] and all(opts.get(k) == v for k, v in {**OPTIONS, "num_ctx": NUM_CTX[ds]}.items())
                    and resp.get("prompt_eval_count") == r["prompt_eval_count"] and resp.get("eval_count") == r["eval_count"]
                    and rc.get("error") == r["error"] and rc.get("model") == MODEL):
                rec_bad.append((r["qi"], r["repeat"]))
            pq = state["parquet"][ds]
            if not (r["gold"] == pq["answers"][r["qi"]] == prepared[ds]["questions"][r["qi"]]["gold"]):
                gold_bad.append((r["qi"], r["repeat"]))
            tail = prompts.get(r["prompt_sha256"], {}).get("user", "").split("Use the provided mapping")[-1]
            if pq["questions"][r["qi"]] not in tail or not tail.rstrip().endswith("label:"):
                q_bad.append(r["qi"])
            totals["calls"] += 1
            if r["error"] is not None:
                totals["errors"] += 1
                continue
            ok, parsed = lenient(r["output"], r["gold"])
            st, se = strict(r["output"], r["gold"]), subem(r["output"], r["gold"])
            totals["parsed"] += parsed
            totals["strict_true"] += st
            totals["subem_true"] += se
            if ok != r["lenient_em"] or st != r["strict_em"]:
                totals["rescore_mismatch"] += 1
            per_q.setdefault((ds, arm), {}).setdefault(r["qi"], []).append(ok)
            strict_q.setdefault((ds, arm), {}).setdefault(r["qi"], []).append(st)
            subem_q.setdefault((ds, arm), {}).setdefault(r["qi"], []).append(se)
        rep_bad = [q for q, s in by_q.items() if len(s) != 1]
        check(f"{key}: receipt equals record (prompt hash, output, seed, options, token counts)", not rec_bad, f"mismatches: {rec_bad[:5]}")
        check(f"{key}: gold label equals parquet and prepared inputs", not gold_bad, f"mismatches: {gold_bad[:5]}")
        check(f"{key}: prompt contains the parquet question", not q_bad, f"missing: {q_bad[:5]}")
        check(f"{key}: same prompt across the repeats of a question", not rep_bad)
        users = {r["qi"]: prompts[r["prompt_sha256"]]["user"] for r in recs if r["prompt_sha256"] in prompts}
        heads = {q: u.split("Use the provided mapping")[0].rstrip() for q, u in users.items()}
        if arm == "lc":
            check(f"{key}: one shared context across all questions", len(set(heads.values())) == 1 and all(r["bm25_idx"] is None for r in recs))
        else:
            prep_idx = {q["qi"]: q["low"]["bm25_idx"] for q in prepared[ds]["questions"]}
            idx_ok = all(r["bm25_idx"] == prep_idx[r["qi"]] and len(r["bm25_idx"]) == 1 for r in recs)
            groups = {}
            for q, h in heads.items():
                groups.setdefault(prep_idx[q][0], set()).add(h)
            check(f"{key}: top-1 chunk equals prepared index; same index gives the same memory text",
                  idx_ok and all(len(s) == 1 for s in groups.values()) and len({next(iter(s)) for s in groups.values()}) == len(groups)
                  and all(u.startswith("Memory 1:\n") for u in users.values()), f"{len(groups)} distinct chunks")
        pairs_ctx = set()
        for block in state["parquet"][ds]["context"].split("\n\n"):
            m = re.fullmatch(r"(.+?)\s*label: (\d+)", block.strip(), flags=re.S)
            if m:
                pairs_ctx.add((" ".join(m.group(1).split()), m.group(2)))
        sample = sorted(users)[:: max(1, len(users) // 10)]
        ex_total = ex_found = split_examples = 0
        for q in sample:
            blocks = heads[q].split("\n\n")[1:-1]  # first and last blocks may be cut by the chunker or truncation
            for block in blocks:
                if WRAP_RE.search(block):  # an example split across two memorized chunks
                    split_examples += 1
                    block = WRAP_RE.sub(" ", block)
                m = re.fullmatch(r"(.+?)\s*label: (\d+)", block.strip(), flags=re.S)
                if m:
                    ex_total += 1
                    ex_found += (" ".join(m.group(1).split()), m.group(2)) in pairs_ctx
        check(f"{key}: visible examples come from the dataset context", ex_total > 0 and ex_found == ex_total,
              f"{ex_found} of {ex_total} (text, label) examples in {len(sample)} sampled prompts found in the parquet context; {split_examples} split by a chunk boundary")
        flag = "nn_match_bm25" if arm == "bm25" else "nn_match_lc"
        for q in COHORT[ds]:
            if q in users:
                lab = nearest_label(heads[q], state["parquet"][ds]["questions"][q])
                nn_agree["n"] += 1
                nn_agree["agree"] += (lab in state["parquet"][ds]["answers"][q]) == prepared[ds]["questions"][q]["low"][flag]

    check("rescoring: lenient and strict flags equal an independent rescoring of every output",
          totals["rescore_mismatch"] == 0, f"{totals['rescore_mismatch']} of {totals['calls']} differ")
    check("call errors at most 2% per arm (failure rule)", totals["errors"] <= 0.02 * totals["calls"], f"{totals['errors']} errors")
    check("parse rate at least 90% (format rule)", totals["parsed"] >= 0.9 * (totals["calls"] - totals["errors"]),
          f"{totals['parsed']} of {totals['calls'] - totals['errors']} parsed")

    # Recompute the analysis from the per-question means
    mean = lambda v: float(np.mean(v))
    rec = {"datasets": {}}
    diffs, conc, aligned, disc = [], [], [], []
    for ds in COHORT:
        lc = {q: mean(v) for q, v in per_q[(ds, "lc")].items()}
        bm = {q: mean(v) for q, v in per_q[(ds, "bm25")].items()}
        qs = sorted(set(lc) & set(bm))
        nn = {q["qi"]: q["low"] for q in prepared[ds]["questions"]}
        d = [bm[q] - lc[q] for q in qs]
        c = [bm[q] - lc[q] for q in qs if nn[q]["nn_match_bm25"] == nn[q]["nn_match_lc"]]
        al = [(bm[q] - lc[q]) if nn[q]["nn_match_bm25"] else (lc[q] - bm[q]) for q in qs if nn[q]["nn_match_bm25"] != nn[q]["nn_match_lc"]]
        dd = [bm[q] - lc[q] for q in qs if nn[q]["nn_match_bm25"] != nn[q]["nn_match_lc"]]
        diffs.append(d); conc.append(c); aligned.append(al); disc.append(dd)
        flips = lambda arm: mean([len(set(per_q[(ds, arm)][q])) > 1 for q in qs])
        rec["datasets"][ds] = {
            "n": len(qs), "acc_lc": mean(list(lc.values())), "acc_bm25": mean(list(bm.values())), "gap": boot([d]),
            "strict_acc_lc": mean([mean(v) for v in strict_q[(ds, "lc")].values()]),
            "strict_acc_bm25": mean([mean(v) for v in strict_q[(ds, "bm25")].values()]),
            "upstream_subem_acc_lc": mean([mean(v) for v in subem_q[(ds, "lc")].values()]),
            "upstream_subem_acc_bm25": mean([mean(v) for v in subem_q[(ds, "bm25")].values()]),
            "flip_share_lc": flips("lc"), "flip_share_bm25": flips("bm25"),
            "concordant": boot([c]), "discordant_aligned": boot([al]), "n_discordant": len(al),
            "support_mean_lc": mean([nn[q]["support_lc"] for q in qs]), "support_mean_bm25": mean([nn[q]["support_bm25"] for q in qs]),
            "nn_rate_lc": mean([nn[q]["nn_match_lc"] for q in qs]), "nn_rate_bm25": mean([nn[q]["nn_match_bm25"] for q in qs]),
            "prompt_tokens_bm25": mean([nn[q]["prompt_tokens_bm25"] for q in qs]), "prompt_tokens_lc": mean([nn[q]["prompt_tokens_lc"] for q in qs])}
        check(f"{ds}: discordant count equals PROTOCOL.md", len(al) == DISCORDANT[ds], f"{len(al)} (protocol {DISCORDANT[ds]})")
        pt = rec["datasets"][ds]
        check(f"{ds}: control prompt-token means equal PROTOCOL.md and differ by at most 3%",
              (round(pt["prompt_tokens_lc"]), round(pt["prompt_tokens_bm25"])) == PROMPT_TOKENS[ds]
              and abs(pt["prompt_tokens_bm25"] - pt["prompt_tokens_lc"]) / pt["prompt_tokens_lc"] <= 0.03,
              f"{pt['prompt_tokens_bm25']:.1f} vs {pt['prompt_tokens_lc']:.1f}")
    rec["primary"] = boot(diffs)
    rec["primary"]["verdict"] = verdict(rec["primary"]["ci95"])
    rec["primary"]["paper_gap"] = PAPER_GAP
    rec["primary"]["paper_gap_inside_ci"] = rec["primary"]["ci95"][0] <= PAPER_GAP <= rec["primary"]["ci95"][1]
    rec["primary_other_seed"] = boot(diffs, seed=7)
    new_d = [d for ds, d in zip(COHORT, diffs) if ds in NEW]
    rec["primary_new"] = boot(new_d)
    rec["primary_new"]["verdict"] = verdict(rec["primary_new"]["ci95"])
    rec["mechanism_new"] = {"concordant": boot([c for ds, c in zip(COHORT, conc) if ds in NEW]),
                            "discordant_aligned": boot([a for ds, a in zip(COHORT, aligned) if ds in NEW])}
    rec["mechanism"] = {"concordant": boot(conc), "discordant_aligned": boot(aligned), "discordant": boot(disc)}
    rec["mechanism"]["concordant_verdict"] = verdict(rec["mechanism"]["concordant"]["ci95"])
    rec["totals"] = totals
    rec["nn_rederived_agreement"] = nn_agree
    check("primary interval stable under a second bootstrap seed",
          all(abs(x - y) <= 0.015 for x, y in zip(rec["primary"]["ci95"], rec["primary_other_seed"]["ci95"])),
          f"{rec['primary']['ci95']} vs {rec['primary_other_seed']['ci95']}")

    # Compare with the producer's reported numbers
    an = json.loads(f[f"results/analysis-{state['tag']}.json"])
    pairs = [("primary.point", an["primary"]["point"], rec["primary"]["point"], 1e-9),
             ("primary.ci95[0]", an["primary"]["ci95"][0], rec["primary"]["ci95"][0], CI_TOL),
             ("primary.ci95[1]", an["primary"]["ci95"][1], rec["primary"]["ci95"][1], CI_TOL),
             ("primary.n", an["primary"]["n"], rec["primary"]["n"], 0),
             ("mechanism.concordant.point", an["mechanism"]["nn_concordant_gap"]["point"], rec["mechanism"]["concordant"]["point"], 1e-9),
             ("mechanism.concordant.n", an["mechanism"]["nn_concordant_gap"]["n"], rec["mechanism"]["concordant"]["n"], 0),
             ("mechanism.aligned.point", an["mechanism"]["nn_discordant_aligned_gap"]["point"], rec["mechanism"]["discordant_aligned"]["point"], 1e-9),
             ("mechanism.aligned.ci95[0]", an["mechanism"]["nn_discordant_aligned_gap"]["ci95"][0], rec["mechanism"]["discordant_aligned"]["ci95"][0], CI_TOL),
             ("mechanism.aligned.ci95[1]", an["mechanism"]["nn_discordant_aligned_gap"]["ci95"][1], rec["mechanism"]["discordant_aligned"]["ci95"][1], CI_TOL),
             ("mechanism.discordant.point", an["mechanism"]["nn_discordant_gap"]["point"], rec["mechanism"]["discordant"]["point"], 1e-9)]
    for ds in COHORT:
        a, r = an["datasets"][ds], rec["datasets"][ds]
        le = a["lenient_em"]
        pairs += [(f"{ds}.acc_lc", le["acc_lc"], r["acc_lc"], 1e-9), (f"{ds}.acc_bm25", le["acc_bm25"], r["acc_bm25"], 1e-9),
                  (f"{ds}.gap.point", le["gap"]["point"], r["gap"]["point"], 1e-9),
                  (f"{ds}.gap.ci95[0]", le["gap"]["ci95"][0], r["gap"]["ci95"][0], CI_TOL),
                  (f"{ds}.gap.ci95[1]", le["gap"]["ci95"][1], r["gap"]["ci95"][1], CI_TOL),
                  (f"{ds}.n", le["n_questions"], r["n"], 0),
                  (f"{ds}.flip_share_lc", le["flip_share_lc"], r["flip_share_lc"], 1e-9),
                  (f"{ds}.flip_share_bm25", le["flip_share_bm25"], r["flip_share_bm25"], 1e-9),
                  (f"{ds}.strict.acc_lc", a["strict_em"]["acc_lc"], r["strict_acc_lc"], 1e-9),
                  (f"{ds}.strict.acc_bm25", a["strict_em"]["acc_bm25"], r["strict_acc_bm25"], 1e-9),
                  (f"{ds}.concordant.point", a["nn_concordant_gap"]["point"], r["concordant"]["point"], 1e-9),
                  (f"{ds}.aligned.point", a["nn_discordant_aligned_gap"]["point"], r["discordant_aligned"]["point"], 1e-9),
                  (f"{ds}.aligned.n", a["nn_discordant_aligned_gap"]["n"], r["n_discordant"], 0),
                  (f"{ds}.support_mean_lc", a["support_mean_lc"], r["support_mean_lc"], 1e-9),
                  (f"{ds}.support_mean_bm25", a["support_mean_bm25"], r["support_mean_bm25"], 1e-9),
                  (f"{ds}.nn_rate_lc", a["nn_match_rate_lc"], r["nn_rate_lc"], 1e-9),
                  (f"{ds}.nn_rate_bm25", a["nn_match_rate_bm25"], r["nn_rate_bm25"], 1e-9)]
    an_new = json.loads(f[f"results/analysis-{state['a1']}-new.json"])
    pairs += [("new.primary.point", an_new["primary"]["point"], rec["primary_new"]["point"], 1e-9),
              ("new.primary.ci95[0]", an_new["primary"]["ci95"][0], rec["primary_new"]["ci95"][0], CI_TOL),
              ("new.primary.ci95[1]", an_new["primary"]["ci95"][1], rec["primary_new"]["ci95"][1], CI_TOL),
              ("new.primary.n", an_new["primary"]["n"], rec["primary_new"]["n"], 0),
              ("new.aligned.point", an_new["mechanism"]["nn_discordant_aligned_gap"]["point"], rec["mechanism_new"]["discordant_aligned"]["point"], 1e-9),
              ("new.aligned.ci95[0]", an_new["mechanism"]["nn_discordant_aligned_gap"]["ci95"][0], rec["mechanism_new"]["discordant_aligned"]["ci95"][0], CI_TOL),
              ("new.aligned.ci95[1]", an_new["mechanism"]["nn_discordant_aligned_gap"]["ci95"][1], rec["mechanism_new"]["discordant_aligned"]["ci95"][1], CI_TOL),
              ("new.concordant.point", an_new["mechanism"]["nn_concordant_gap"]["point"], rec["mechanism_new"]["concordant"]["point"], 1e-9)]
    off = [(n, x, y) for n, x, y, tol in pairs if abs(x - y) > tol]
    check(f"analysis-{state['tag']}.json: {len(pairs)} reported numbers equal the recomputation", not off, f"differences: {off[:5]}")
    check(f"analysis-{state['tag']}.json: verdicts follow the PROTOCOL.md rules",
          an["primary"]["verdict"].startswith(rec["primary"]["verdict"])
          and an["mechanism"]["nn_concordant_verdict"].startswith(rec["mechanism"]["concordant_verdict"]),
          f"primary {rec['primary']['verdict']}, concordant {rec['mechanism']['concordant_verdict']}")
    return checks, rec


def corruptions(state):
    """Planted corruptions applied to copies of the raw bytes; each must make validate() fail."""
    rd_b = state["arms"][("nlu", "bm25")]
    rd_c = state["arms"][("trec_fine", "lc")]
    prog = f"{rd_b}/progress.jsonl"

    def lines(s):
        return s["files"][prog].decode().splitlines()

    def put(s, ls, path=prog):
        s["files"][path] = ("\n".join(ls) + "\n").encode()

    def edit(s, i, fn, path=prog):
        ls = s["files"][path].decode().splitlines()
        r = json.loads(ls[i])
        fn(r)
        ls[i] = json.dumps(r)
        put(s, ls, path)

    def reorder(s):
        ls = lines(s)
        ls[0], ls[7] = ls[7], ls[0]
        put(s, ls)

    def swap_outputs(s):
        ls = [json.loads(x) for x in lines(s)]
        i = next(k for k, r in enumerate(ls) if r["lenient_em"])
        j = next(k for k, r in enumerate(ls) if not r["lenient_em"] and r["qi"] != ls[i]["qi"])
        oi, oj = ls[i]["output"], ls[j]["output"]
        ls[i]["output"], ls[j]["output"] = oj, oi
        ls[i]["lenient_em"], ls[i]["strict_em"] = lenient(oj, ls[i]["gold"])[0], strict(oj, ls[i]["gold"])
        ls[j]["lenient_em"], ls[j]["strict_em"] = lenient(oi, ls[j]["gold"])[0], strict(oi, ls[j]["gold"])
        put(s, [json.dumps(r) for r in ls])

    def score_flip(s):
        edit(s, 3, lambda r: r.update(lenient_em=not r["lenient_em"]))

    def drop_question(s):
        put(s, lines(s)[5:])

    def add_dev_question(s):
        ls = lines(s)
        r = json.loads(ls[0])
        r.update(qi=150, seed=1150)
        put(s, [json.dumps(r)] + ls)

    def duplicate(s):
        ls = lines(s)
        put(s, ls[:1] + ls)

    def label_flip(s):
        def fn(r):
            g = str((int(r["gold"][0]) + 1) % 68)
            r["gold"] = [g]
            r["lenient_em"] = lenient(r["output"], [g])[0]
            r["strict_em"] = strict(r["output"], [g])
        edit(s, 10, fn)

    def output_and_score_change(s):
        def fn(r):
            r["output"] = "label: " + r["gold"][0]
            r["lenient_em"] = True
        ls = [json.loads(x) for x in lines(s)]
        i = next(k for k, r in enumerate(ls) if not r["lenient_em"])
        edit(s, i, fn)

    def seed_change(s):
        edit(s, 2, lambda r: r.update(seed=r["seed"] + 1))

    def prepared_nn_flip(s):
        p = json.loads(s["files"]["results/prepared/nlu.json"])
        q = p["questions"][30]["low"]
        q["nn_match_bm25"] = not q["nn_match_bm25"]
        s["files"]["results/prepared/nlu.json"] = json.dumps(p).encode()

    def analysis_number(s):
        path = f"results/analysis-{s['tag']}.json"
        a = json.loads(s["files"][path])
        a["primary"]["point"] += 0.01
        s["files"][path] = json.dumps(a).encode()

    def receipt_digest(s):
        path = f"{rd_c}/manifest.json"
        m = json.loads(s["files"][path])
        m["model_digest"] = "46e0c10c039e" + m["model_digest"][12:]
        s["files"][path] = json.dumps(m).encode()

    def window_edit(s):
        w = json.loads(s["files"]["results/a1-window-check.json"])
        w["identical_of_120"] = 119
        s["files"]["results/a1-window-check.json"] = json.dumps(w).encode()

    def ctx_edit(s):
        path = f"{rd_b}/receipts/q000_r0.json.gz"
        rc = json.loads(s["files"][path])
        rc["request_options"]["num_ctx"] = 32768
        s["files"][path] = json.dumps(rc).encode()

    def prompt_tamper(s):
        path = next(p for p in s["files"] if p.startswith(f"{rd_c}/prompts/"))
        d = json.loads(s["files"][path])
        d["user"] = d["user"].replace("label: 1", "label: 2", 1)
        s["files"][path] = json.dumps(d).encode()

    tests = [("reorder two progress records", reorder),
             ("swap outputs of two questions, flags made consistent", swap_outputs),
             ("score change: flip one lenient flag", score_flip),
             ("score change: edit an output to the gold label and mark it correct", output_and_score_change),
             ("score change: primary point in the analysis file +1 point", analysis_number),
             ("membership: drop one question's 5 records", drop_question),
             ("membership: add a question outside the cohort (qi 150)", add_dev_question),
             ("membership: duplicate a record", duplicate),
             ("label flip: change a gold label, flags made consistent", label_flip),
             ("label flip: nearest-example flag in sealed prepared inputs", prepared_nn_flip),
             ("window check record edited to 119 of 120", window_edit),
             ("num_ctx in one receipt changed to 32768", ctx_edit),
             ("seed changed on one record", seed_change),
             ("model digest swapped in a manifest", receipt_digest),
             ("prompt file text edited", prompt_tamper)]
    out = []
    for name, fn in tests:
        s = dict(state)
        s["files"] = dict(state["files"])
        fn(s)
        try:
            ch, _ = validate(s)
            failed = [c["name"] for c in ch if not c["ok"]]
        except Exception as exc:  # a crash on corrupted input also counts as rejection
            failed = [f"exception {type(exc).__name__}: {exc}"]
        out.append({"name": name, "rejected": bool(failed), "caught_by": failed[:3]})
    return out


def main():
    global lenient
    base, name = sys.argv[1], sys.argv[2]
    suffix = ""
    if "--sealed-parse" in sys.argv:
        lenient, suffix = lenient_sealed, "-sealedparse"
    path = os.path.join(PKG, "results", f"{name}{suffix}-validation.json")
    if os.path.exists(path):
        raise SystemExit(f"{path} exists; a validation record is never overwritten")
    state = load_state(base, name)
    tag = name
    checks, rec = validate(state)
    ctests = corruptions(state)
    inputs = {p: sha(b) for p, b in sorted(state["files"].items())
              if p.endswith(("progress.jsonl", "manifest.json", "done.json")) or p.startswith(("results/analysis", "results/extension", "results/prepared", "results/freeze", "results/a1-window", "PROTOCOL", "AMENDMENT"))}
    inputs[PARQUET] = state["parquet_sha256"]
    out = {"validator": "validate/validate_a1.py" + (" --sealed-parse" if suffix else ""),
           "parse_rule": "sealed prefix rule restated" if suffix else "PROTOCOL.md text read as the whole first line", "label": "separately implemented local validation", "tag": tag,
           "inputs": inputs,
           "inputs_note": "progress, manifest, done and analysis files hashed as read; 4,800 receipts and every prompt file read and cross-checked but not listed",
           "passed": all(c["ok"] for c in checks), "checks": checks, "corruption_tests": ctests,
           "recomputed": {"primary_endpoint": rec["primary"]["point"], **rec}}
    with open(path, "x") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({"passed": out["passed"], "failed": [c["name"] for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in ctests), "of": len(ctests),
                      "primary": rec["primary"], "primary_new": rec["primary_new"], "mechanism": rec["mechanism"],
                      "mechanism_new": rec["mechanism_new"]}, indent=1))


if __name__ == "__main__":
    main()
