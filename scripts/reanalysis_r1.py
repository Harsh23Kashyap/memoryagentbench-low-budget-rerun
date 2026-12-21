"""Fix round 1, ruling 1: re-analysis of stored outputs (no model calls, post-seal, not a sealed test).

Reads the sealed main run (BANKING77 20-99, CLINC150 0-99) and the amendment 1 main run (NLU, TREC Coarse,
TREC Fine 0-99) and writes results/reanalysis-r1.json (refuses to overwrite):
- the held-out 99 discordant questions split by which arm alone holds the gold-label nearest example, with
  per-question win, tie and loss counts and the interaction (gap when only BM25 matches minus gap when only
  long context matches);
- a context-clustered interval (two-stage bootstrap: memorized contexts, then questions) beside the
  question-level stratified interval for the 300 new, the 480 pooled and the 99 held-out discordant questions;
- per-set heterogeneity of the 480 pool (Cochran Q on the per-set gaps, bootstrap standard errors);
- oracle-router headroom: per-question best arm in sample, and a split-repeat version that picks the arm on
  repeats 0 to 2 and scores it on repeats 3 and 4;
- scope facts: maximum Qwen prompt token count reported by Ollama per run (num_ctx 8192 check), seed reuse
  across runs, and question overlap between TREC Coarse and TREC Fine.
Bootstrap: 10,000 resamples, resampling stream 20261209 (the sealed analyze.py value).
"""
import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "../../toolkit")
from prt import integrity  # noqa: E402

B = 10000
STREAM = 20261209
SEALED = {"banking77": ("main", range(20, 100)), "clinc150": ("main", range(100))}
NEW = {"nlu": ("main-a1", range(100)), "trec_coarse": ("main-a1", range(100)), "trec_fine": ("main-a1", range(100))}


def load_run(run):
    by_q = defaultdict(list)
    seeds, max_prompt, n = [], 0, 0
    with open(os.path.join(PKG, "results", "runs", run, "progress.jsonl")) as f:
        for line in f:
            r = json.loads(line)
            n += 1
            seeds.append(r["seed"])
            max_prompt = max(max_prompt, r.get("prompt_eval_count") or 0)
            if r["error"] is None:
                by_q[r["qi"]].append((r["repeat"], 1.0 if r["lenient_em"] else 0.0))
    return {q: [v for _, v in sorted(rs)] for q, rs in by_q.items()}, seeds, max_prompt, n


def load_all():
    data, scope = {}, {"runs": {}}
    for ds, (tag, cohort) in {**SEALED, **NEW}.items():
        prep = {q["qi"]: q for q in json.load(open(os.path.join(PKG, "results", "prepared", f"{ds}.json")))["questions"]}
        lc, s_lc, m_lc, n_lc = load_run(f"{tag}-{ds}-lc-low")
        bm, s_bm, m_bm, n_bm = load_run(f"{tag}-{ds}-bm25-low")
        rows = []
        for qi in cohort:
            p = prep[qi]["low"]
            rows.append({"ds": ds, "qi": qi, "lc": lc[qi], "bm": bm[qi],
                         "m_bm": p["nn_match_bm25"], "m_lc": p["nn_match_lc"], "qsha": prep[qi]["question_sha256"]})
        data[ds] = rows
        for arm, seeds, mx, n in (("lc", s_lc, m_lc, n_lc), ("bm25", s_bm, m_bm, n_bm)):
            scope["runs"][f"{tag}-{ds}-{arm}-low"] = {"calls": n, "unique_seeds": len(set(seeds)),
                                                      "max_prompt_eval_count": mx}
    return data, scope


def mean(x):
    return float(np.mean(x)) if len(x) else float("nan")


def strat_boot(groups, stat=lambda a: a.mean()):
    """Question-level percentile interval: resample questions within each stratum, pooled mean."""
    rng = np.random.default_rng(STREAM)
    arrays = [np.asarray(g, float) for g in groups if len(g)]
    total = sum(len(a) for a in arrays)
    point = sum(a.sum() for a in arrays) / total
    stats = np.empty(B)
    for i in range(B):
        stats[i] = sum(a[rng.integers(0, len(a), len(a))].sum() for a in arrays) / total
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return {"point": float(point), "ci95": [float(lo), float(hi)], "n": int(total), "se": float(stats.std(ddof=1))}


def cluster_boot(groups):
    """Context-clustered percentile interval: resample memorized contexts with replacement, then questions within."""
    rng = np.random.default_rng(STREAM)
    arrays = [np.asarray(g, float) for g in groups if len(g)]
    k = len(arrays)
    stats = np.empty(B)
    for i in range(B):
        picks = rng.integers(0, k, k)
        num = den = 0.0
        for j in picks:
            a = arrays[j]
            num += a[rng.integers(0, len(a), len(a))].sum()
            den += len(a)
        stats[i] = num / den
    lo, hi = np.percentile(stats, [2.5, 97.5])
    point = sum(a.sum() for a in arrays) / sum(len(a) for a in arrays)
    return {"point": float(point), "ci95": [float(lo), float(hi)], "clusters": k,
            "note": f"{k} contexts; a percentile bootstrap over so few clusters is coarse and only bounds the spread"}


def gap(r):
    return mean(r["bm"]) - mean(r["lc"])


def aligned(r):
    return gap(r) if r["m_bm"] else -gap(r)


def wtl(rows, key):
    w = t = l = 0
    for r in rows:
        v = key(r)
        if v > 1e-12:
            w += 1
        elif v < -1e-12:
            l += 1
        else:
            t += 1
    return {"matched_arm_better": w, "tied": t, "matched_arm_worse": l, "n": len(rows)}


def group_block(rows_by_ds, label):
    allrows = [r for rs in rows_by_ds.values() for r in rs]
    return {"label": label, "n": len(allrows),
            "acc_bm25": mean([mean(r["bm"]) for r in allrows]), "acc_lc": mean([mean(r["lc"]) for r in allrows]),
            "gap_bm25_minus_lc": strat_boot([[gap(r) for r in rs] for rs in rows_by_ds.values()]),
            "per_dataset_n": {d: len(rs) for d, rs in rows_by_ds.items()}}


def discordant_split(data, sets):
    only_bm = {d: [r for r in data[d] if r["m_bm"] and not r["m_lc"]] for d in sets}
    only_lc = {d: [r for r in data[d] if r["m_lc"] and not r["m_bm"]] for d in sets}
    disc = {d: only_bm[d] + only_lc[d] for d in sets}
    out = {
        "only_bm25_match": group_block(only_bm, "only the BM25 context holds the gold-label nearest example"),
        "only_lc_match": group_block(only_lc, "only the long-context window holds the gold-label nearest example"),
        "aligned_question_level": strat_boot([[aligned(r) for r in rs] for rs in disc.values()]),
        "aligned_context_clustered": cluster_boot([[aligned(r) for r in rs] for rs in disc.values()]),
        "win_tie_loss_matched_arm": wtl([r for rs in disc.values() for r in rs], aligned),
        "win_tie_loss_only_bm25_match": wtl([r for rs in only_bm.values() for r in rs], gap),
        "win_tie_loss_only_lc_match": wtl([r for rs in only_lc.values() for r in rs], lambda r: -gap(r)),
    }
    # interaction: BM25-minus-LC gap when only BM25 matches minus the same gap when only LC matches
    rng = np.random.default_rng(STREAM)
    a = {d: np.array([gap(r) for r in only_bm[d]]) for d in sets}
    b = {d: np.array([gap(r) for r in only_lc[d]]) for d in sets}
    na, nb = sum(len(v) for v in a.values()), sum(len(v) for v in b.values())
    point = sum(v.sum() for v in a.values()) / na - sum(v.sum() for v in b.values()) / nb
    stats = np.empty(B)
    for i in range(B):
        sa = sum(v[rng.integers(0, len(v), len(v))].sum() for v in a.values() if len(v)) / na
        sb = sum(v[rng.integers(0, len(v), len(v))].sum() for v in b.values() if len(v)) / nb
        stats[i] = sa - sb
    lo, hi = np.percentile(stats, [2.5, 97.5])
    out["interaction_gap_only_bm25_minus_gap_only_lc"] = {"point": float(point), "ci95": [float(lo), float(hi)],
                                                          "n_only_bm25": na, "n_only_lc": nb}
    return out


def oracle(data, sets):
    best_fixed, insample, split = {}, [], []
    per_ds = {}
    for d in sets:
        rows = data[d]
        acc_bm = mean([mean(r["bm"]) for r in rows])
        acc_lc = mean([mean(r["lc"]) for r in rows])
        per_ds[d] = {"acc_bm25": acc_bm, "acc_lc": acc_lc}
    tot_bm = [mean(r["bm"]) for d in sets for r in data[d]]
    tot_lc = [mean(r["lc"]) for d in sets for r in data[d]]
    fixed_arm = "bm25" if mean(tot_bm) >= mean(tot_lc) else "lc"
    ins_groups, split_groups, split_fixed_groups, match_groups = [], [], [], []
    for d in sets:
        g_ins, g_split, g_fixed, g_match = [], [], [], []
        for r in data[d]:
            fixed = mean(r["bm"]) if fixed_arm == "bm25" else mean(r["lc"])
            g_ins.append(max(mean(r["bm"]), mean(r["lc"])) - fixed)
            sel_bm, sel_lc = mean(r["bm"][:3]), mean(r["lc"][:3])
            if sel_bm > sel_lc:
                pick = r["bm"][3:]
            elif sel_lc > sel_bm:
                pick = r["lc"][3:]
            else:
                pick = r["bm"][3:] if fixed_arm == "bm25" else r["lc"][3:]
            fixed_held = mean(r["bm"][3:]) if fixed_arm == "bm25" else mean(r["lc"][3:])
            g_split.append(mean(pick) - fixed_held)
            g_fixed.append(fixed_held)
            if r["m_bm"] != r["m_lc"]:
                routed = mean(r["bm"]) if r["m_bm"] else mean(r["lc"])
            else:
                routed = fixed
            g_match.append(routed - fixed)
        ins_groups.append(g_ins)
        split_groups.append(g_split)
        split_fixed_groups.append(g_fixed)
        match_groups.append(g_match)
    return {"best_fixed_arm": fixed_arm, "acc_best_fixed": max(mean(tot_bm), mean(tot_lc)),
            "acc_bm25": mean(tot_bm), "acc_lc": mean(tot_lc), "per_dataset": per_ds,
            "headroom_in_sample_oracle": strat_boot(ins_groups),
            "headroom_split_repeat_oracle": strat_boot(split_groups),
            "split_repeat_fixed_arm_acc_on_repeats_3_4": mean([x for g in split_fixed_groups for x in g]),
            "headroom_gold_label_match_router": strat_boot(match_groups),
            "notes": ["in-sample oracle picks the better arm per question on the same 5 repeats it is scored on, so it is an upper bound inflated by sampling noise",
                      "split-repeat oracle picks on repeats 0 to 2 and is scored on repeats 3 and 4; ties go to the best fixed arm",
                      "the match router needs the gold label (nearest-example match), so it is an oracle diagnostic, not a usable rule"]}


def heterogeneity(data, sets):
    per = {}
    for d in sets:
        per[d] = strat_boot([[gap(r) for r in data[d]]])
    w = {d: 1.0 / per[d]["se"] ** 2 for d in sets}
    pooled_fe = sum(w[d] * per[d]["point"] for d in sets) / sum(w.values())
    q = sum(w[d] * (per[d]["point"] - pooled_fe) ** 2 for d in sets)
    df = len(sets) - 1
    if df == 4:
        p = math.exp(-q / 2) * (1 + q / 2)
    elif df == 2:
        p = math.exp(-q / 2)
    else:
        p = None
    i2 = max(0.0, (q - df) / q) if q > 0 else 0.0
    return {"per_dataset_gap": {d: {"point": per[d]["point"], "ci95": per[d]["ci95"], "se": per[d]["se"], "n": per[d]["n"]} for d in sets},
            "cochran_q": q, "df": df, "p_chi2": p, "i_squared": i2,
            "range": [min(per[d]["point"] for d in sets), max(per[d]["point"] for d in sets)]}


def main():
    data, scope = load_all()
    new = list(NEW)
    allsets = list(SEALED) + new
    out = {"label": "fix round 1 re-analysis of stored outputs (post-seal, descriptive and interval re-analysis, not a sealed test)",
           "bootstrap_resamples": B, "resampling_stream": STREAM, "unit": "question; accuracy is the mean of 5 repeats, lenient parse",
           "inputs": {}}
    for ds, (tag, _) in {**SEALED, **NEW}.items():
        for arm in ("lc", "bm25"):
            p = f"results/runs/{tag}-{ds}-{arm}-low/progress.jsonl"
            out["inputs"][p] = integrity.sha256_file(os.path.join(PKG, p))
    out["heldout_discordant_99"] = discordant_split(data, new)
    out["sealed_discordant_69"] = discordant_split(data, list(SEALED))
    for name, sets in (("a1_new_300", new), ("a1_pooled_480", allsets), ("sealed_180", list(SEALED))):
        out[name] = {"question_level": strat_boot([[gap(r) for r in data[d]] for d in sets]),
                     "context_clustered": cluster_boot([[gap(r) for r in data[d]] for d in sets])}
    out["banking77_80"] = strat_boot([[gap(r) for r in data["banking77"]]])
    out["pool_heterogeneity_480"] = heterogeneity(data, allsets)
    out["oracle_router"] = {"a1_pooled_480": oracle(data, allsets), "a1_new_300": oracle(data, new)}
    coarse = {r["qsha"] for r in data["trec_coarse"]}
    fine = {r["qsha"] for r in data["trec_fine"]}
    scope["trec_question_overlap"] = {"coarse_questions": len(coarse), "fine_questions": len(fine),
                                      "shared_question_sha256": len(coarse & fine)}
    scope["seed_scope"] = ("seed = 1000 x (repeat + 1) + question index; unique within each run directory; the same seed "
                           "recurs across the two arms of a dataset by design (paired) and across datasets for equal question indices")
    scope["max_prompt_eval_count_all_a1_runs"] = max(v["max_prompt_eval_count"] for k, v in scope["runs"].items() if k.startswith("main-a1"))
    out["scope"] = scope
    path = os.path.join(PKG, "results", "reanalysis-r1.json")
    with integrity.open_new(path) as f:
        json.dump(out, f, indent=1)
    h = out["heldout_discordant_99"]
    print(json.dumps({k: h[k] for k in ("aligned_question_level", "aligned_context_clustered", "win_tie_loss_matched_arm",
                                         "interaction_gap_only_bm25_minus_gap_only_lc")}, indent=1))
    print(json.dumps({k: h[k]["gap_bm25_minus_lc"] for k in ("only_bm25_match", "only_lc_match")}, indent=1))
    print(json.dumps({n: out[n] for n in ("a1_new_300", "a1_pooled_480", "banking77_80")}, indent=1))
    print(json.dumps(out["pool_heterogeneity_480"], indent=1))
    print(json.dumps({k: (v if not isinstance(v, dict) or "point" not in v else v) for k, v in out["oracle_router"]["a1_pooled_480"].items() if k != "per_dataset"}, indent=1))
    print(json.dumps(scope["trec_question_overlap"]), scope["max_prompt_eval_count_all_a1_runs"])
    print(json.dumps({k: v for k, v in scope["runs"].items()}, indent=0))


if __name__ == "__main__":
    main()
