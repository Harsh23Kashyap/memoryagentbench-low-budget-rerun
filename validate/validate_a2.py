"""Second implementation for AMENDMENT-2.md: the within-question nearest-example intervention on 99 questions.

Written from AMENDMENT-2.md, the raw run outputs (progress.jsonl, receipts, manifest), the sealed edit
file and edited prompts, the amendment 1 main-run outputs and prompts, the sealed prepared inputs and the
dataset parquet. It imports no package code. The edits are rebuilt by diffing each edited prompt against
the unedited amendment 1 prompt and re-deriving which example the amendment's rules pick.

Usage: validate_a2.py <run tag> [--partial] [--record NAME]
  Reads results/runs/<run tag>/ and, once it exists, results/analysis-<run tag>.json.
  Writes results/<run tag>-validation.json (never overwrites one). With --partial (run still going) it
  checks the records written so far, skips completeness and the analysis comparison, and writes
  /tmp/<run tag>-validation-partial.json instead.
"""
import gzip
import hashlib
import json
import os
import re
import string
import sys
from collections import Counter

import numpy as np
import pandas as pd

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARQUET = ("../../cache/datasets/"
           "ai-hyz-MemoryAgentBench-7ea0669/Test_Time_Learning-00000-of-00001.parquet")

# Fixed by AMENDMENT-2.md and AMENDMENT-1.md
MODEL = "qwen2.5:7b-instruct-q4_K_M"
DIGEST_PREFIX = "845dbda0ea48"
OLLAMA_VERSION = "0.32.1"
OPTIONS = {"temperature": 0.7, "num_predict": 20, "num_ctx": 8192}
KEEP_ALIVE = "5m"
DATASETS = ("nlu", "trec_coarse", "trec_fine")
ROWS = {"nlu": "icl_nlu_8296shot_balance", "trec_coarse": "icl_trec_coarse_6600shot_balance",
        "trec_fine": "icl_trec_fine_6400shot_balance"}
CONDITIONS = ("near_remove", "far_remove", "near_insert", "far_insert")
REPEATS = 5
STATED = {"n": 99, "per_dataset": {"nlu": 24, "trec_coarse": 35, "trec_fine": 40},
          "matched_by": {"bm25": 63, "lc": 36}, "decoy_is_u": 71,
          "insert_char_delta": {0: 71, -1: 20, 1: 8}, "min_gold_in_m": 4, "mean_gold_in_m": 18.5}
SYSTEM = "You are a helpful assistant that can read the context and memorize it for future retrieval."
MARGIN = 0.05
B = 10000
STREAM = 20261209
CI_TOL = 0.01
CL_TOL = 0.03  # 3 clusters: the cluster bootstrap is coarse, so a looser tolerance than CI_TOL
A1_TAG = "main-a1"
LABEL_RE = re.compile(r"label: (\d+)")
WRAP_RE = re.compile(r"\s*<Assistant> I have learned the examples.*?The following context is the examples I have learned:\s*", re.S)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path):
    with open(path, "rb") as f:
        return f.read()


def load_state(tag, partial):
    files = {}
    run = f"results/runs/{tag}"
    for name in ("manifest.json", "progress.jsonl", "done.json"):
        p = os.path.join(PKG, run, name)
        if os.path.exists(p):
            files[f"{run}/{name}"] = read(p)
    rdir = os.path.join(PKG, run, "receipts")
    for n in sorted(os.listdir(rdir)):
        files[f"{run}/receipts/{n}"] = gzip.decompress(read(os.path.join(rdir, n)))
    seal = json.loads(read(os.path.join(PKG, "results/freeze-a2.json")))
    files["results/freeze-a2.json"] = read(os.path.join(PKG, "results/freeze-a2.json"))
    for p in seal["files"]:
        files[p] = read(os.path.join(PKG, p))
    pdir = os.path.join(PKG, "results/prepared/a2-prompts")
    for n in sorted(os.listdir(pdir)):
        files[f"results/prepared/a2-prompts/{n}"] = gzip.decompress(read(os.path.join(pdir, n)))
    for ds in DATASETS:
        files[f"results/prepared/{ds}.json"] = read(os.path.join(PKG, f"results/prepared/{ds}.json"))
        for arm in ("lc", "bm25"):
            rd = f"results/runs/{A1_TAG}-{ds}-{arm}-low"
            files[f"{rd}/progress.jsonl"] = read(os.path.join(PKG, rd, "progress.jsonl"))
            d = os.path.join(PKG, rd, "prompts")
            for n in sorted(os.listdir(d)):
                files[f"{rd}/prompts/{n}"] = gzip.decompress(read(os.path.join(d, n)))
    files["results/main-a1-validation.json"] = read(os.path.join(PKG, "results/main-a1-validation.json"))
    ap = f"results/analysis-{tag}.json"
    if not partial and os.path.exists(os.path.join(PKG, ap)):
        files[ap] = read(os.path.join(PKG, ap))
    df = pd.read_parquet(PARQUET)
    parquet = {}
    for ds, row in ROWS.items():
        r = df[df["metadata"].apply(lambda m: m["source"]) == row].iloc[0]
        parquet[ds] = {"questions": [str(q) for q in r["questions"]],
                       "answers": [[str(a) for a in ans] for ans in r["answers"]]}
    return {"tag": tag, "run": run, "partial": partial, "files": files, "parquet": parquet,
            "parquet_sha256": sha(read(PARQUET))}


# Metric definitions. Lenient: the sealed prefix rule on the first line (amendment 1's parse, which
# AMENDMENT-2.md keeps); the PROTOCOL.md whole-line reading is counted beside it. Strict: upstream scorer.
def parse_sealed(output):
    first = (output or "").strip().split("\n", 1)[0]
    m = re.match(r"\s*(?:label\s*:?\s*)?(\d+)\b", first, flags=re.IGNORECASE)
    return m.group(1) if m else None


def parse_whole_line(output):
    lines = (output or "").strip().splitlines()
    m = re.fullmatch(r"(?i)(?:label\s*:\s*)?(\d+)\.?", lines[0].strip() if lines else "")
    return m.group(1) if m else None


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


# "word-set" tokens: of five readings tried, only lowercase [a-z0-9']+ fits the recorded Jaccard values
TOKENS = {"apostrophe_words": lambda t: set(re.findall(r"[a-z0-9']+", t.lower())), "word_chars": lambda t: set(re.findall(r"\w+", t.lower()))}
TOKENIZER = "apostrophe_words"


def words(t):
    return TOKENS[TOKENIZER](t)


def examples(user):
    """Split the memorized part of a prompt into (texts, labels): texts[i] precedes labels[i]."""
    head = user.split("Use the provided mapping")[0]
    parts = LABEL_RE.split(head)
    texts, labels = parts[0::2], parts[1::2]
    return texts, labels


def example_text(chunk):
    chunk = WRAP_RE.sub(" ", chunk)
    return chunk.split("\n\n")[-1] if "\n\n" in chunk else chunk


def jaccards(texts, labels, question, rejoin=False):
    """Sealed reading: an example split by a memorized-chunk wrapper is not a candidate (None). rejoin=True scores it."""
    qw = words(question)
    out = []
    for t in texts[: len(labels)]:
        if WRAP_RE.search(t) and not rejoin:
            out.append(None)
            continue
        ew = words(example_text(t))
        out.append(len(qw & ew) / len(qw | ew) if ew else -1.0)
    return out


def farthest(cands, jac, nearest):
    """AMENDMENT-2.md: lowest Jaccard, ties to the example closest in position to the nearest one, then the earliest."""
    if not cands:
        return None
    return min(cands, key=lambda k: (round(jac[k], 9), abs(k - nearest), k))


def boot(strata, seed=STREAM, b=B):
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


def cluster(strata, seed=STREAM, b=B):
    """Resample the contexts (strata) with replacement, then questions within each drawn context."""
    rng = np.random.default_rng(seed)
    arrs = [np.asarray(s, float) for s in strata if len(s)]
    stats = np.empty(b)
    for i in range(b):
        tot = cnt = 0.0
        for c in rng.integers(0, len(arrs), size=len(arrs)):
            a = arrs[c]
            tot += a[rng.integers(0, len(a), size=len(a))].sum()
            cnt += len(a)
        stats[i] = tot / cnt
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return [float(lo), float(hi)]


def reading(r_ci, i_ci):
    r_up, i_up = r_ci[0] > 0, i_ci[0] > 0
    if r_up and i_up:
        return "a"
    if r_up != i_up:
        return "b"
    if all(-MARGIN <= x <= MARGIN for x in (*r_ci, *i_ci)):
        return "c"
    return "d"


def validate(state):
    checks = []

    def check(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    f, run, partial = state["files"], state["run"], state["partial"]
    seal = json.loads(f["results/freeze-a2.json"])
    bad = [p for p, h in seal["files"].items() if sha(f[p]) != h]
    check("seal: every file in results/freeze-a2.json matches its sealed sha256", not bad, f"{len(seal['files'])} files; changed: {bad}")
    edits = json.loads(f["results/prepared/a2-edits.json"])
    man = json.loads(f[f"{run}/manifest.json"])
    check("manifest: edits sha256 equals the sealed edit file", man.get("edits_sha256") == sha(f["results/prepared/a2-edits.json"]))
    check("manifest: backbone, server and settings are AMENDMENT-2.md's",
          man.get("model") == MODEL and str(man.get("model_digest", "")).startswith(DIGEST_PREFIX)
          and man.get("ollama_version") == OLLAMA_VERSION and man.get("num_ctx") == 8192
          and man.get("temperature") == 0.7 and man.get("num_predict") == 20 and man.get("keep_alive") == KEEP_ALIVE
          and man.get("amendment") == "AMENDMENT-2.md" and man.get("args", {}).get("repeats") == REPEATS,
          f"{man.get('model')} {str(man.get('model_digest'))[:12]} {man.get('ollama_version')}")

    # Cohort from the sealed prepared inputs
    prepared = {ds: json.loads(f[f"results/prepared/{ds}.json"]) for ds in DATASETS}
    cohort = {}
    for ds in DATASETS:
        for q in prepared[ds]["questions"]:
            qi = int(q["qi"])
            lo = q["low"]
            if 0 <= qi < 100 and lo["nn_match_bm25"] != lo["nn_match_lc"]:
                cohort[(ds, qi)] = "bm25" if lo["nn_match_bm25"] else "lc"
    rows = {(r["dataset"], r["qi"]): r for r in edits["questions"]}
    per_ds = Counter(ds for ds, _ in cohort)
    by_arm = Counter(cohort.values())
    check("cohort: the 99 discordant questions rebuilt from the prepared inputs equal the edit file's questions",
          set(rows) == set(cohort) and len(rows) == len(edits["questions"]) == STATED["n"]
          and dict(per_ds) == STATED["per_dataset"] and dict(by_arm) == STATED["matched_by"]
          and all(rows[k]["matched_arm"] == cohort[k] and rows[k]["unmatched_arm"] != cohort[k] for k in cohort),
          f"{len(cohort)} rebuilt; per dataset {dict(per_ds)}; matched by {dict(by_arm)}")
    check("cohort: gold labels equal the parquet answers",
          all([rows[k]["gold"]] == state["parquet"][k[0]]["answers"][k[1]] for k in rows))

    # Unedited prompts and outputs from the amendment 1 main run
    a1_ok = json.loads(f["results/main-a1-validation.json"])
    orig_prompt, orig_acc = {}, {}
    a1_hash_bad = []
    for ds in DATASETS:
        for arm in ("lc", "bm25"):
            rd = f"results/runs/{A1_TAG}-{ds}-{arm}-low"
            p = f"{rd}/progress.jsonl"
            if a1_ok["inputs"].get(p) != sha(f[p]):
                a1_hash_bad.append(p)
            first = {}
            for line in f[p].decode().splitlines():
                r = json.loads(line)
                if r["error"] is None and (r["qi"], r["repeat"]) not in first:
                    first[(r["qi"], r["repeat"])] = r
            for (qi, rep), r in first.items():
                if (ds, qi) not in rows:
                    continue
                orig_prompt.setdefault((ds, qi, arm), set()).add(r["prompt_sha256"])
                g = state["parquet"][ds]["answers"][qi]
                orig_acc.setdefault((ds, qi, arm), []).append(parse_sealed(r["output"]) in g)
    check("unedited outputs: amendment 1 progress files equal the hashes in the passed main-a1 validation", not a1_hash_bad, f"changed: {a1_hash_bad}")
    check("unedited outputs: 5 successful repeats and one prompt per question and arm",
          all(len(orig_acc.get((ds, qi, arm), [])) == REPEATS and len(orig_prompt.get((ds, qi, arm), ())) == 1
              for (ds, qi) in rows for arm in ("lc", "bm25")))

    # Rebuild every edit from the prompts
    edit_bad, rule_bad, char = [], [], {"remove": Counter(), "insert_near": Counter(), "insert_match": 0}
    decoy_is_u, gold_in_m, nn_after_agree, ties = 0, [], 0, 0
    sens = Counter()
    split_nearest = []
    tok = None
    try:
        import tiktoken
        tok = tiktoken.get_encoding("o200k_base")
    except Exception:
        pass
    tok_bad = 0
    for (ds, qi), row in rows.items():
        question = state["parquet"][ds]["questions"][qi]
        g, M, U = row["gold"], row["matched_arm"], row["unmatched_arm"]
        users = {}
        for arm in (M, U):
            h = next(iter(orig_prompt[(ds, qi, arm)]))
            d = json.loads(f[f"results/runs/{A1_TAG}-{ds}-{arm}-low/prompts/{h}.json.gz"] if f"results/runs/{A1_TAG}-{ds}-{arm}-low/prompts/{h}.json.gz" in f else f[f"results/runs/{A1_TAG}-{ds}-{arm}-low/prompts/{h}.json"])
            users[arm] = d["user"]
            if sha(d["user"].encode()) != h or row["original_prompt_sha256"][arm] != h or d["system"] != SYSTEM:
                edit_bad.append((ds, qi, arm, "original prompt hash"))
        ex = {arm: examples(users[arm]) for arm in (M, U)}
        jac = {arm: jaccards(*ex[arm], question) for arm in (M, U)}
        best = {arm: max(j for j in jac[arm] if j is not None) for arm in (M, U)}
        for arm in (M, U):
            jr = jaccards(*ex[arm], question, rejoin=True)
            top = max(jr)
            if top > best[arm]:
                split_nearest.append((ds, qi, arm, "gold" if ex[arm][1][jr.index(top)] == g else "not gold"))
        argmax = {arm: [k for k, j in enumerate(jac[arm]) if j == best[arm]] for arm in (M, U)}
        ties += any(len(argmax[a]) > 1 for a in (M, U))
        labs_m = ex[M][1]
        gold_in_m.append(sum(lab == g for lab in labs_m))
        edited = {}
        for cond in CONDITIONS:
            c = row["conditions"][cond]
            arm = c["arm"]
            pth = next((p for p in (f"results/prepared/a2-prompts/{c['prompt_sha256']}.json.gz",
                                    f"results/prepared/a2-prompts/{c['prompt_sha256']}.json") if p in f), None)
            if pth is None or arm != (M if cond.endswith("remove") else U):
                edit_bad.append((ds, qi, cond, "missing prompt or wrong arm"))
                continue
            d = json.loads(f[pth])
            if sha(d["user"].encode()) != c["prompt_sha256"] or d["system"] != SYSTEM:
                edit_bad.append((ds, qi, cond, "edited prompt hash"))
            t0, l0 = ex[arm]
            t1, l1 = examples(d["user"])
            tail0, tail1 = users[arm].split("Use the provided mapping", 1)[1], d["user"].split("Use the provided mapping", 1)[1]
            diff = [k for k in range(len(l0)) if len(l1) == len(l0) and l0[k] != l1[k]]
            if t0 != t1 or tail0 != tail1 or len(diff) != 1:
                edit_bad.append((ds, qi, cond, f"not one label change: {len(diff)}"))
                continue
            k = diff[0]
            if (l0[k], l1[k]) != (c["old_label"], c["new_label"]):
                edit_bad.append((ds, qi, cond, "label values"))
            edited[cond] = k
            dchar = len(d["user"]) - len(users[arm])
            if dchar != c["char_delta"]:
                edit_bad.append((ds, qi, cond, "char delta"))
            if tok is not None and len(tok.encode(d["user"])) != len(tok.encode(users[arm])):
                tok_bad += 1
        if len(edited) != 4:
            continue
        nr, fr, ni, fi = (edited[c] for c in CONDITIONS)
        u = ex[U][1][ni]
        decoy = u if len(u) == len(g) else None
        if decoy is None:
            cnt = Counter(lab for lab in labs_m if lab != g and len(lab) == len(g))
            top = max(cnt.values())
            decoy = str(min(int(x) for x, n in cnt.items() if n == top))
        decoy_is_u += decoy == u
        for arm, k in ((M, nr), (U, ni)):
            qw = TOKENS["word_chars"](question)
            j2 = []
            for t in ex[arm][0][: len(ex[arm][1])]:
                ew = TOKENS["word_chars"](example_text(t))
                j2.append(-1.0 if WRAP_RE.search(t) else (len(qw & ew) / len(qw | ew) if ew else -1.0))
            sens[arm == M and "near_remove" or "near_insert"] += j2[k] == max(j2)
        rule = {
            "near_remove is a nearest example of M with the gold label": nr in argmax[M] and labs_m[nr] == g,
            "near_insert is a nearest example of U without the gold label": ni in argmax[U] and u != g,
            "removal decoy follows the rule": row["decoy"] == decoy and row["conditions"]["near_remove"]["new_label"] == decoy
                                              and row["conditions"]["far_remove"]["new_label"] == decoy,
            "far_remove is the most distant other gold example": fr == farthest([k for k, lab in enumerate(labs_m) if lab == g and k != nr and jac[M][k] is not None], jac[M], nr),
            "far_insert is the most distant other wrong example with u's digit count":
                fi == farthest([k for k, lab in enumerate(ex[U][1]) if lab != g and len(lab) == len(u) and k != ni and jac[U][k] is not None], jac[U], ni),
            "recorded Jaccard values equal the recomputed ones": abs(jac[M][nr] - row["conditions"]["near_remove"]["jaccard"]) < 1e-6
                and abs(jac[M][fr] - row["conditions"]["far_remove"]["jaccard"]) < 1e-6
                and abs(jac[U][ni] - row["conditions"]["near_insert"]["jaccard"]) < 1e-6
                and abs(jac[U][fi] - row["conditions"]["far_insert"]["jaccard"]) < 1e-6,
            "insertions write the gold label": row["conditions"]["near_insert"]["new_label"] == g == row["conditions"]["far_insert"]["new_label"],
        }
        for name, ok in rule.items():
            if not ok:
                rule_bad.append((ds, qi, name))
        cd = {c: row["conditions"][c]["char_delta"] for c in CONDITIONS}
        char["remove"][(cd["near_remove"], cd["far_remove"])] += 1
        char["insert_near"][cd["near_insert"]] += 1
        char["insert_match"] += cd["near_insert"] == cd["far_insert"]
        after = labs_m[:nr] + [decoy] + labs_m[nr + 1:]
        nn_after_agree += (after[argmax[M][0]] == g) == row["conditions"]["near_remove"]["nn_match_after"]
    check("edits: every edited prompt equals its unedited amendment 1 prompt except one label, with the recorded old and new label and character delta",
          not edit_bad, f"{len(edit_bad)} problems: {edit_bad[:5]}")
    check("edits: each edit is the one AMENDMENT-2.md's rules pick (nearest, decoy, most distant, digit count)",
          not rule_bad, f"{len(rule_bad)} problems: {rule_bad[:5]}; {ties} questions with tied nearest examples")
    check("edits: removal edits change 0 characters; insertion edits are identical between near and far, 71 at 0, 20 at -1, 8 at +1",
          dict(char["remove"]) == {(0, 0): 99} and char["insert_match"] == 99
          and dict(char["insert_near"]) == STATED["insert_char_delta"],
          f"removal {dict(char['remove'])}; insertion near {dict(char['insert_near'])}; near equals far on {char['insert_match']}")
    check("edits: d is u on 71 of 99 questions", decoy_is_u == STATED["decoy_is_u"], f"{decoy_is_u}")
    check("edits: M holds at least 4 gold-label examples, mean as stated",
          min(gold_in_m) >= STATED["min_gold_in_m"] and round(float(np.mean(gold_in_m)), 1) == STATED["mean_gold_in_m"],
          f"min {min(gold_in_m)}, mean {np.mean(gold_in_m):.2f}")
    if tok is not None:
        check("edits: o200k token count unchanged by every edit", tok_bad == 0, f"{tok_bad} of 396 changed")
    nn_info = (f"{nn_after_agree} of 99 near_remove nn_match_after flags agree with the first-listed nearest example's label; "
               f"under \\w+ word tokens instead of [a-z0-9']+ tokens the edited near example is still a nearest one on "
               f"{sens['near_remove']} of 99 (near_remove) and {sens['near_insert']} of 99 (near_insert); "
               f"examples split by a chunk wrapper are not candidates in the sealed reading; rejoined, one would be the nearest on "
               f"{len(split_nearest)} question-arm pairs: {split_nearest}")

    # Outputs
    lines = f[f"{run}/progress.jsonl"].decode().splitlines()
    recs = [json.loads(x) for x in lines]
    order = [(r["dataset"], r["qi"]) for r in edits["questions"]]
    expected = [(ds, qi, c, rep) for ds, qi in order for c in CONDITIONS for rep in range(REPEATS)]
    pos = {k: i for i, k in enumerate(expected)}
    first, errors, dup, out_bad, rcpt_bad, parsed, whole_line_diff = {}, 0, 0, [], [], 0, 0
    max_tokens = 0
    last = -1
    order_ok = True
    for r in recs:
        key = (r["dataset"], r["qi"], r["condition"], r["repeat"])
        if key not in pos:
            out_bad.append((key, "outside the design"))
            continue
        if pos[key] < last:
            order_ok = False
        last = max(last, pos[key])
        if r["error"] is not None:
            errors += 1
            continue
        if key in first:
            dup += 1
            continue
        first[key] = r
        ds, qi, cond, rep = key
        row = rows.get((ds, qi))
        c = row["conditions"][cond]
        g = state["parquet"][ds]["answers"][qi]
        p = parse_sealed(r["output"])
        parsed += p is not None
        whole_line_diff += (p in g) != (parse_whole_line(r["output"]) in g)
        max_tokens = max(max_tokens, r.get("prompt_eval_count") or 0)
        ok = (r["seed"] == 1000 * (rep + 1) + qi and r["arm"] == c["arm"] and r["gold"] == g
              and r["prompt_sha256"] == c["prompt_sha256"] and r["old_label"] == c["old_label"]
              and r["new_label"] == c["new_label"] and r["decoy"] == row["decoy"]
              and r["parsed"] == p and r["lenient_em"] == (p in g) and r["strict_em"] == strict(r["output"], g))
        if not ok:
            out_bad.append((key, "fields or rescoring"))
        rp = f"{run}/receipts/{ds}_q{qi:03d}_{cond}_r{rep}.json.gz"
        rc = f.get(rp)
        if rc is None:
            rcpt_bad.append((key, "missing"))
            continue
        rc = json.loads(rc)
        opts = rc.get("request_options", "")
        opts_s = opts if isinstance(opts, str) else repr(opts)
        want = f"'temperature': 0.7, 'seed': {r['seed']}, 'num_predict': 20, 'num_ctx': 8192"
        if (want not in opts_s or rc.get("model") != MODEL or rc.get("prompt_sha256") != c["prompt_sha256"]
                or f"'content': {r['output']!r}" not in str(rc.get("response"))):
            rcpt_bad.append((key, "content"))
    n_calls = len(recs)
    check("outputs: every record belongs to the design and records appear in run order (question, condition, repeat)",
          order_ok and not [x for x in out_bad if x[1] == "outside the design"], f"{len(recs)} records")
    check("outputs: no second successful record for a call", dup == 0, f"{dup} duplicates")
    check("outputs: seeds, arms, gold, prompt hashes and labels match the design; lenient and strict flags equal an independent rescoring",
          not [x for x in out_bad if x[1] != "outside the design"], f"{len(out_bad)} problems: {out_bad[:3]}")
    check("receipts: one per successful call, with the request options, model, prompt hash and output",
          not rcpt_bad, f"{len(rcpt_bad)} problems: {rcpt_bad[:3]}")
    check("call errors at most 2% (failure rule)", errors <= 0.02 * max(n_calls, 1), f"{errors} of {n_calls}")
    check("parse rate at least 90% (format rule)", parsed >= 0.9 * max(len(first), 1), f"{parsed} of {len(first)}")
    check("largest server prompt count under 8,192 tokens", max_tokens < 8192, f"{max_tokens}")
    if not partial:
        check("completeness: 1,980 successful calls, 5 repeats of 4 conditions for 99 questions",
              len(first) == len(expected) == 1980 and f"{run}/done.json" in f, f"{len(first)} of {len(expected)}")

    # Recompute the endpoints
    acc = {}
    for (ds, qi, cond, rep), r in first.items():
        acc.setdefault((ds, qi), {}).setdefault(cond, []).append(parse_sealed(r["output"]) in state["parquet"][ds]["answers"][qi])
    done = [k for k in order if all(len(acc.get(k, {}).get(c, [])) == REPEATS for c in CONDITIONS)]
    cons = {n: {ds: [] for ds in DATASETS} for n in ("removal", "insertion", "removal_total", "insertion_total",
                                                      "far_remove_vs_original", "far_insert_vs_original",
                                                      "decoy_copy_near_minus_far", "old_label_kept_near_minus_far")}
    arms = {n: {} for n in ("removal", "insertion")}
    levels = {}
    for ds, qi in done:
        row = rows[(ds, qi)]
        a = {c: float(np.mean(acc[(ds, qi)][c])) for c in CONDITIONS}
        om = float(np.mean(orig_acc[(ds, qi, row["matched_arm"])]))
        ou = float(np.mean(orig_acc[(ds, qi, row["unmatched_arm"])]))
        outp = {c: [parse_sealed(first[(ds, qi, c, rep)]["output"]) for rep in range(REPEATS)] for c in CONDITIONS}
        vals = {"removal": a["far_remove"] - a["near_remove"], "insertion": a["near_insert"] - a["far_insert"],
                "removal_total": om - a["near_remove"], "insertion_total": a["near_insert"] - ou,
                "far_remove_vs_original": a["far_remove"] - om, "far_insert_vs_original": a["far_insert"] - ou,
                "decoy_copy_near_minus_far": np.mean([x == row["decoy"] for x in outp["near_remove"]]) - np.mean([x == row["decoy"] for x in outp["far_remove"]]),
                "old_label_kept_near_minus_far": np.mean([x == row["conditions"]["near_insert"]["old_label"] for x in outp["near_insert"]])
                                                 - np.mean([x == row["conditions"]["far_insert"]["old_label"] for x in outp["far_insert"]])}
        for n, v in vals.items():
            cons[n][ds].append(float(v))
        arms["removal"].setdefault(row["matched_arm"], {}).setdefault(ds, []).append(vals["removal"])
        arms["insertion"].setdefault(row["unmatched_arm"], {}).setdefault(ds, []).append(vals["insertion"])
        for c in CONDITIONS:
            levels.setdefault(c, []).append(a[c])
        levels.setdefault("original_matched", []).append(om)
        levels.setdefault("original_unmatched", []).append(ou)
    rec = {"questions_complete": len(done), "calls": n_calls, "call_errors": errors,
           "parse_rate": parsed / len(first) if first else None,
           "whole_line_reading_differs_on": whole_line_diff, "max_prompt_eval_count": max_tokens,
           "levels": {k: float(np.mean(v)) for k, v in levels.items()}, "contrasts": {}, "by_arm": {},
           "nn_after_note": nn_info}
    if done:
        for n, groups in cons.items():
            g = [groups[ds] for ds in DATASETS if groups[ds]]
            rec["contrasts"][n] = {**boot(g), "context_clustered": cluster(g),
                                   "per_dataset": {ds: boot([groups[ds]]) for ds in DATASETS if groups[ds]}}
        for n, by in arms.items():
            rec["by_arm"][n] = {arm: boot([by[arm][ds] for ds in sorted(by[arm])]) for arm in sorted(by)}
        rec["reading"] = reading(rec["contrasts"]["removal"]["ci95"], rec["contrasts"]["insertion"]["ci95"])

    ap = f"results/analysis-{state['tag']}.json"
    if not partial:
        if ap not in f:
            check("analysis file exists", False, ap)
        else:
            an = json.loads(f[ap])
            check("analysis: input hashes equal the progress file and the sealed edit file",
                  an["inputs"].get(f"{run}/progress.jsonl") == sha(f[f"{run}/progress.jsonl"])
                  and an["inputs"].get("results/prepared/a2-edits.json") == sha(f["results/prepared/a2-edits.json"]))
            check("analysis: calls, errors, parse rate and complete questions recomputed",
                  an["calls"] == n_calls and an["call_errors"] == errors and an["questions_complete"] == len(done)
                  and abs(an["parse_rate"] - rec["parse_rate"]) < 1e-12)
            pt = [n for n in cons if abs(an["contrasts"][n]["point"] - rec["contrasts"][n]["point"]) > 1e-9]
            pt += [f"{n}/{ds}" for n in cons for ds in rec["contrasts"][n]["per_dataset"]
                   if abs(an["contrasts"][n]["per_dataset"][ds]["point"] - rec["contrasts"][n]["per_dataset"][ds]["point"]) > 1e-9]
            pt += [f"{n}/{arm}" for n in arms for arm in rec["by_arm"][n]
                   if abs(an["by_arm"][n][arm]["point"] - rec["by_arm"][n][arm]["point"]) > 1e-9]
            pt += [f"level {k}" for k in rec["levels"] if abs(an["levels"].get(k, -9) - rec["levels"][k]) > 1e-9]
            check("analysis: every contrast, per-dataset and per-arm point and every level recomputed exactly", not pt, f"differ: {pt[:6]}")
            ci = [n for n in cons if max(abs(x - y) for x, y in zip(an["contrasts"][n]["ci95"], rec["contrasts"][n]["ci95"])) > CI_TOL]
            check(f"analysis: question-level intervals within {CI_TOL} of a separate bootstrap", not ci, f"differ: {ci}")
            # The analysis stores {"ci95": [lo, hi], "clusters": k}; cluster() here returns [lo, hi].
            def _cl(v):
                return v["ci95"] if isinstance(v, dict) else v
            cl = {n: [round(x - y, 4) for x, y in zip(_cl(an["contrasts"][n]["context_clustered"]), rec["contrasts"][n]["context_clustered"])] for n in cons}
            rec["context_clustered_difference"] = cl
            check(f"analysis: context-clustered intervals within {CL_TOL} of a separate cluster bootstrap",
                  all(abs(d) <= CL_TOL for v in cl.values() for d in v), f"differences: {cl}")
            check("analysis: sealed reading recomputed", an["verdict"].startswith(f"({rec['reading']})") or an["verdict"] == rec["reading"],
                  f"analysis {an['verdict']!r}, recomputed {rec['reading']!r}")
            check("analysis: failure list consistent with the errors and parse rate",
                  bool(an["failure"]) == (errors > 0.02 * n_calls or rec["parse_rate"] < 0.9))
    return checks, rec


def corruptions(state):
    """Planted corruptions on copies of the raw bytes; each must make validate() fail."""
    run = state["run"]
    prog = f"{run}/progress.jsonl"

    def lines(s):
        return s["files"][prog].decode().splitlines()

    def put(s, ls):
        s["files"][prog] = ("\n".join(ls) + "\n").encode()

    def edit(s, i, fn):
        ls = lines(s)
        r = json.loads(ls[i])
        fn(r)
        ls[i] = json.dumps(r)
        put(s, ls)

    def rescore(r):
        p = parse_sealed(r["output"])
        r.update(parsed=p, lenient_em=p in r["gold"], strict_em=strict(r["output"], r["gold"]))

    def reorder(s):
        ls = lines(s)
        ls[0], ls[7] = ls[7], ls[0]
        put(s, ls)

    def score_flip(s):
        edit(s, 3, lambda r: r.update(lenient_em=not r["lenient_em"]))

    def output_to_gold(s):
        ls = [json.loads(x) for x in lines(s)]
        i = next(k for k, r in enumerate(ls) if not r["lenient_em"])
        edit(s, i, lambda r: (r.update(output="label: " + r["gold"][0]), rescore(r)))

    def swap_conditions(s):
        ls = [json.loads(x) for x in lines(s)]
        a, b = ls[0], ls[5]  # near_remove r0 and far_remove r0 of the first question
        a["condition"], b["condition"] = b["condition"], a["condition"]
        ls[0], ls[5] = b, a
        put(s, [json.dumps(r) for r in ls])

    def drop_question(s):
        put(s, lines(s)[20:])

    def add_outside(s):
        r = json.loads(lines(s)[0])
        r.update(qi=0 if r["qi"] != 0 else 1, seed=1000 + (0 if r["qi"] != 0 else 1))
        put(s, [json.dumps(r)] + lines(s))

    def duplicate(s):
        ls = lines(s)
        put(s, ls[:1] + ls)

    def label_flip(s):
        def fn(r):
            r["gold"] = [str(int(r["gold"][0]) + 1)]
            rescore(r)
        edit(s, 10, fn)

    def seed_change(s):
        edit(s, 2, lambda r: r.update(seed=r["seed"] + 1))

    def edits_label(s):
        e = json.loads(s["files"]["results/prepared/a2-edits.json"])
        c = e["questions"][3]["conditions"]["far_insert"]
        c["new_label"] = str(int(c["new_label"]) + 1)
        s["files"]["results/prepared/a2-edits.json"] = json.dumps(e).encode()

    def prepared_nn_flip(s):
        p = json.loads(s["files"]["results/prepared/trec_fine.json"])
        lo = p["questions"][0]["low"]
        lo["nn_match_bm25"] = not lo["nn_match_bm25"]
        s["files"]["results/prepared/trec_fine.json"] = json.dumps(p).encode()

    def prompt_second_label(s):
        e = json.loads(s["files"]["results/prepared/a2-edits.json"])
        h = e["questions"][0]["conditions"]["near_insert"]["prompt_sha256"]
        path = next(p for p in s["files"] if p.startswith(f"results/prepared/a2-prompts/{h}"))
        d = json.loads(s["files"][path])
        d["user"] = d["user"].replace("label: 1\n", "label: 2\n", 1)
        s["files"][path] = json.dumps(d).encode()

    def receipt_ctx(s):
        path = next(p for p in s["files"] if p.startswith(f"{run}/receipts/"))
        rc = json.loads(s["files"][path])
        rc["request_options"] = str(rc["request_options"]).replace("'num_ctx': 8192", "'num_ctx': 32768")
        s["files"][path] = json.dumps(rc).encode()

    def digest(s):
        m = json.loads(s["files"][f"{run}/manifest.json"])
        m["model_digest"] = "46e0c10c039e" + m["model_digest"][12:]
        s["files"][f"{run}/manifest.json"] = json.dumps(m).encode()

    def unedited_output(s):
        e = json.loads(s["files"]["results/prepared/a2-edits.json"])
        q = e["questions"][0]
        p = f"results/runs/{A1_TAG}-{q['dataset']}-{q['matched_arm']}-low/progress.jsonl"
        ls = s["files"][p].decode().splitlines()
        i = next(k for k, x in enumerate(ls) if json.loads(x)["qi"] == q["qi"])
        r = json.loads(ls[i])
        r["output"] = "label: 999"
        ls[i] = json.dumps(r)
        s["files"][p] = ("\n".join(ls) + "\n").encode()

    def analysis_point(s):
        ap = f"results/analysis-{s['tag']}.json"
        a = json.loads(s["files"][ap])
        a["contrasts"]["removal"]["point"] += 0.01
        s["files"][ap] = json.dumps(a).encode()

    def analysis_verdict(s):
        ap = f"results/analysis-{s['tag']}.json"
        a = json.loads(s["files"][ap])
        a["verdict"] = "a" if not str(a["verdict"]).startswith("a") else "d"
        s["files"][ap] = json.dumps(a).encode()

    tests = [("reorder two progress records", reorder),
             ("score change: flip one lenient flag", score_flip),
             ("score change: an output edited to the gold label, flags made consistent", output_to_gold),
             ("swap the condition labels of a near and a far record", swap_conditions),
             ("membership: add a concordant question outside the cohort", add_outside),
             ("membership: duplicate a successful record", duplicate),
             ("label flip: gold label changed on a record, flags made consistent", label_flip),
             ("label flip: nearest-example flag in the sealed prepared inputs", prepared_nn_flip),
             ("label flip: new label of one far_insert edit in the sealed edit file", edits_label),
             ("edited prompt gets a second label change", prompt_second_label),
             ("seed changed on one record", seed_change),
             ("num_ctx in one receipt changed to 32768", receipt_ctx),
             ("model digest swapped in the manifest", digest),
             ("unedited amendment 1 output changed", unedited_output)]
    if not state["partial"]:  # completeness is only checked on a finished run
        tests.append(("membership: drop the first question's 20 records", drop_question))
    if not state["partial"] and f"results/analysis-{state['tag']}.json" in state["files"]:
        tests += [("score change: removal point in the analysis file +1 point", analysis_point),
                  ("sealed reading changed in the analysis file", analysis_verdict)]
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
    tag = sys.argv[1]
    partial = "--partial" in sys.argv
    if not partial and not os.path.exists(os.path.join(PKG, f"results/runs/{tag}/done.json")):
        raise SystemExit(f"results/runs/{tag}/done.json missing: the run has not finished; use --partial")
    # --record NAME writes results/NAME-validation.json (used after a validator fix, so the first record stays as it is)
    rname = sys.argv[sys.argv.index("--record") + 1] if "--record" in sys.argv else tag
    path = f"/tmp/{tag}-validation-partial.json" if partial else os.path.join(PKG, "results", f"{rname}-validation.json")
    if os.path.exists(path) and not partial:
        raise SystemExit(f"{path} exists; a validation record is never overwritten")
    state = load_state(tag, partial)
    checks, rec = validate(state)
    ctests = corruptions(state)
    inputs = {p: sha(b) for p, b in sorted(state["files"].items())
              if p.endswith(("progress.jsonl", "manifest.json", "done.json")) or p.startswith(("results/analysis", "results/freeze", "results/main-a1-validation", "AMENDMENT"))
              or p in ("results/prepared/a2-edits.json",) or re.fullmatch(r"results/prepared/[a-z_]+\.json", p)}
    inputs[PARQUET] = state["parquet_sha256"]
    out = {"validator": "validate/validate_a2.py" + (" --partial" if partial else ""),
           "label": "second implementation, amendment 2", "tag": tag, "partial": partial,
           "parse_rule": "sealed prefix rule restated (amendment 1's lenient parse); the PROTOCOL.md whole-line reading is counted beside it",
           "inputs": inputs,
           "inputs_note": "receipts, the 420 edited prompts and the unedited amendment 1 prompts were read and cross-checked but not listed",
           "passed": all(c["ok"] for c in checks), "checks": checks, "corruption_tests": ctests,
           "recomputed": {"primary_endpoints": {k: rec["contrasts"].get(k) and {x: rec["contrasts"][k][x] for x in ("point", "ci95", "n")} for k in ("removal", "insertion")}, **rec}}
    with open(path, "w" if partial else "x") as fh:
        json.dump(out, fh, indent=1)
    print(json.dumps({"passed": out["passed"], "failed": [(c["name"], c["detail"]) for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in ctests), "of": len(ctests),
                      "not_rejected": [t["name"] for t in ctests if not t["rejected"]],
                      "questions_complete": rec["questions_complete"], "reading": rec.get("reading"), "written": path}, indent=1))


if __name__ == "__main__":
    main()
