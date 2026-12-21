"""Amendment 2: deterministic edited prompts for the within-question intervention (no model calls).

For every held-out discordant question (NLU, TREC Coarse, TREC Fine, questions 0 to 99, low budget, nearest-example
match differs between arms; 99 questions) the matched arm M holds the gold-label nearest example and the other
arm U does not. Four edits, each changing only the label digits of one visible example in place:
  near_remove  (M): the nearest example's gold label becomes the decoy label d
  far_remove   (M): the most distant other gold-label example's label becomes d (control)
  near_insert  (U): the nearest example's wrong label u becomes the gold label g
  far_insert   (U): the most distant other example whose label is wrong and as long as u becomes g (control)
d is U's nearest-example label when it has as many digits as g, else the most frequent wrong label of g's length
in M's visible examples (smallest number on ties). Distant: lowest word-set Jaccard with the question, ties to the
example closest in position to the nearest one, then the earliest. Near and far edits of one kind change the prompt
by the same characters, so the near-minus-far contrast holds length fixed.
Also rebuilds each unedited prompt and checks its sha256 against the sealed amendment 1 run.
Writes results/prepared/a2-edits.json and results/prepared/a2-prompts/<sha256>.json.gz (refuses to overwrite).
Usage: prepare_a2.py [--screen]   (--screen: BANKING77 development questions 0 to 19 instead, a2-screen-edits.json)
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, "../../toolkit")

import mab_ttl as m  # noqa: E402
from prt import integrity  # noqa: E402

A1_SOURCES = {"nlu": "icl_nlu_8296shot_balance", "trec_coarse": "icl_trec_coarse_6600shot_balance",
              "trec_fine": "icl_trec_fine_6400shot_balance"}
m.SOURCES.update(A1_SOURCES)
EXAMPLE = re.compile(r"(?:^|\n)([^\n]*?)\s+label: (\d+)\b")
CONDITIONS = ("near_remove", "far_remove", "near_insert", "far_insert")


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def examples(visible, question):
    qw = m._words(question)
    out = []
    for k, mt in enumerate(EXAMPLE.finditer(visible)):
        w = m._words(mt.group(1).strip())
        out.append({"k": k, "label": mt.group(2), "span": list(mt.span(2)),
                    "jaccard": len(qw & w) / max(1, len(qw | w))})
    return out


def nearest(exs):
    best, score = None, -1.0
    for e in exs:
        if e["jaccard"] > score:
            best, score = e, e["jaccard"]
    return best


def distant(exs, pool, anchor):
    if not pool:
        return None
    return min(pool, key=lambda e: (e["jaccard"], abs(e["k"] - anchor["k"]), e["k"]))


def relabel(visible, ex, new_label):
    a, b = ex["span"]
    return visible[:a] + new_label + visible[b:]


def build_prompt(arm, visible, question):
    return m.lc_prompt(visible, question) if arm == "lc" else m.rag_prompt([visible], question)[0]


def prepare_dataset(ds, cohort, prompt_dir, sealed_runs):
    context, questions, answers = m.load_ttl(ds)
    chunks = m.chunk_text_into_sentences(context)
    wrapped = [m.wrap(c) for c in chunks]
    index = m.BM25Index(wrapped)
    lc_vis = m.lc_context(chunks, m.BUDGETS["low"]["lc_tokens"])
    prep = {q["qi"]: q["low"] for q in json.load(open(os.path.join(PKG, "results", "prepared", f"{ds}.json")))["questions"]}
    sealed_sha = {}
    for arm in ("lc", "bm25"):
        run = sealed_runs.get((ds, arm))
        if run:
            with open(os.path.join(PKG, run, "progress.jsonl")) as f:
                for line in f:
                    r = json.loads(line)
                    sealed_sha[(arm, r["qi"])] = r["prompt_sha256"]
    rows = []
    for qi in cohort:
        p = prep[qi]
        if p["nn_match_bm25"] == p["nn_match_lc"]:
            continue
        q, gold = questions[qi], answers[qi]
        if len(gold) != 1:
            raise SystemExit(f"{ds} q{qi}: expected one gold label, got {gold}")
        g = gold[0]
        _, message = m.rag_prompt([], q)
        idx, _ = index.top(message, 1)
        vis = {"lc": lc_vis, "bm25": wrapped[idx[0]]}
        arm_m = "bm25" if p["nn_match_bm25"] else "lc"
        arm_u = "lc" if arm_m == "bm25" else "bm25"
        ex_m, ex_u = examples(vis[arm_m], q), examples(vis[arm_u], q)
        n_m, n_u = nearest(ex_m), nearest(ex_u)
        if n_m["label"] != g or n_u["label"] == g:
            raise SystemExit(f"{ds} q{qi}: nearest-example labels disagree with the prepared match flags")
        if m.nearest_example_label(vis[arm_m], q) != n_m["label"] or m.nearest_example_label(vis[arm_u], q) != n_u["label"]:
            raise SystemExit(f"{ds} q{qi}: nearest example differs from src/mab_ttl.py")
        u = n_u["label"]
        if len(u) == len(g) and u != g:
            d, d_rule = u, "unmatched arm's nearest label"
        else:
            counts = Counter(e["label"] for e in ex_m if e["label"] != g and len(e["label"]) == len(g))
            d = min(counts, key=lambda lab: (-counts[lab], int(lab))) if counts else None
            d_rule = "most frequent wrong label of the gold length in the matched context" if d else None
        far_m = distant(ex_m, [e for e in ex_m if e["label"] == g and e["k"] != n_m["k"]], n_m)
        far_u = distant(ex_u, [e for e in ex_u if e["label"] != g and len(e["label"]) == len(u) and e["k"] != n_u["k"]], n_u)
        orig = {arm: build_prompt(arm, vis[arm], q) for arm in ("lc", "bm25")}
        for arm in ("lc", "bm25"):
            if (arm, qi) in sealed_sha and sealed_sha[(arm, qi)] != sha(orig[arm]):
                raise SystemExit(f"{ds} q{qi} {arm}: rebuilt prompt differs from the sealed run")
        plan = {"near_remove": (arm_m, n_m, d), "far_remove": (arm_m, far_m, d),
                "near_insert": (arm_u, n_u, g), "far_insert": (arm_u, far_u, g)}
        row = {"dataset": ds, "qi": qi, "gold": g, "matched_arm": arm_m, "unmatched_arm": arm_u,
               "decoy": d, "decoy_rule": d_rule, "n_examples_matched": len(ex_m), "n_examples_unmatched": len(ex_u),
               "gold_examples_matched": sum(e["label"] == g for e in ex_m),
               "gold_examples_unmatched": sum(e["label"] == g for e in ex_u),
               "original_prompt_sha256": {arm: sha(orig[arm]) for arm in orig}, "conditions": {}}
        for cond, (arm, ex, new) in plan.items():
            if ex is None or new is None:
                row["conditions"][cond] = {"available": False, "arm": arm}
                continue
            edited = relabel(vis[arm], ex, new)
            after = m.nearest_example_label(edited, q)
            prompt = build_prompt(arm, edited, q)
            psha = sha(prompt)
            path = os.path.join(prompt_dir, f"{psha}.json.gz")
            if not os.path.exists(path):
                with integrity.open_new(path, "xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
                    gz.write(json.dumps({"system": m.SYSTEM_MESSAGE, "user": prompt}).encode())
            row["conditions"][cond] = {
                "available": True, "arm": arm, "edited_k": ex["k"], "nearest_k": (n_m if arm == arm_m else n_u)["k"],
                "old_label": ex["label"], "new_label": new, "jaccard": round(ex["jaccard"], 6),
                "position_gap": abs(ex["k"] - (n_m if arm == arm_m else n_u)["k"]),
                "char_delta": len(prompt) - len(orig[arm]), "o200k_delta": m.n_tokens(prompt) - m.n_tokens(orig[arm]),
                "nn_match_after": after == g, "prompt_sha256": psha}
        expect = {"near_remove": False, "far_remove": True, "near_insert": True, "far_insert": False}
        for cond, want in expect.items():
            c = row["conditions"][cond]
            if c["available"] and c["nn_match_after"] != want:
                raise SystemExit(f"{ds} q{qi} {cond}: match after the edit is {c['nn_match_after']}, expected {want}")
        rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--screen", action="store_true")
    a = ap.parse_args()
    if integrity.sha256_file(m.TTL_PARQUET) != m.TTL_SHA256:
        raise SystemExit("Test_Time_Learning parquet hash mismatch")
    if a.screen:
        sets = {"banking77": range(0, 20)}
        runs = {("banking77", "lc"): "results/dev/ctx8192-lc-low", ("banking77", "bm25"): "results/dev/ctx8192-bm25-low"}
        name = "a2-screen-edits.json"
    else:
        sets = {ds: range(100) for ds in ("nlu", "trec_coarse", "trec_fine")}
        runs = {(ds, arm): f"results/runs/main-a1-{ds}-{arm}-low" for ds in sets for arm in ("lc", "bm25")}
        name = "a2-edits.json"
    prompt_dir = os.path.join(PKG, "results", "prepared", "a2-prompts")
    os.makedirs(prompt_dir, exist_ok=True)
    rows = []
    for ds, cohort in sets.items():
        rows += prepare_dataset(ds, cohort, prompt_dir, runs)
    avail = {c: sum(r["conditions"][c]["available"] for r in rows) for c in CONDITIONS}
    out = {"label": "amendment 2 edited prompts", "screen": a.screen, "n_questions": len(rows), "available": avail,
           "conditions": list(CONDITIONS), "questions": rows}
    with integrity.open_new(os.path.join(PKG, "results", "prepared", name)) as f:
        json.dump(out, f, indent=1)
    print(name, len(rows), avail)


if __name__ == "__main__":
    main()
