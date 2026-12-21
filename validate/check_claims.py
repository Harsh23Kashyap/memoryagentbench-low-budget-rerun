"""Re-read claim numbers from their JSON pointers. Exit 1 on any mismatch.

Every evidence pointer in claims.json must resolve. For the sealed-run claims (C1, C2, C4, C5, C7, C8, C12,
C20), the amendment 1 claims (C21 to C29) and the fix-round re-analysis claims (C31 to C36) each displayed number is
recomputed from the result file it cites, rounded as shown, and must appear in the claim's display_values and in its text.
The amendment 2 claims (C37, C40 to C44) are recomputed the same way from results/analysis-a2-main.json, and C45
to C47 are checked against the validation, rerun and upstream-fidelity records. With --corruptions it plants wrong values in a copy of claims.json held in memory and requires every one to be rejected.
"""
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def resolve(ref):
    path, _, pointer = ref.partition("#")
    full = os.path.join(PKG, path)
    if not os.path.exists(full):
        raise KeyError(f"{path} not found")
    if not pointer:
        return None
    node = json.load(open(full))
    for part in pointer.strip("/").split("/"):
        node = node[int(part)] if isinstance(node, list) else node[part]
    return node


def fmt(x, digits=1):
    return f"{x:.{digits}f}"


S = "results/a1-summary.json#"
A1P = "results/analysis-main-a1-pooled.json#"
A1N = "results/analysis-main-a1-new.json#"
# (claim id, pointer, scale, displayed text); the displayed text is the number without its sign
EXPECT = [
    ("C21", A1P + "/primary/point", 100, None), ("C21", A1P + "/primary/n", 1, None),
    ("C21", S + "/a1_pooled_primary_producer/point_points", 1, "1.1"),
    ("C21", S + "/a1_pooled_primary_producer/ci95_points/0", 1, "3.1"),
    ("C21", S + "/a1_pooled_primary_producer/ci95_points/1", 1, "5.4"),
    ("C21", S + "/a1_pooled_primary_producer/n", 1, "480"),
    ("C21", S + "/a1_pooled_primary_producer/paper_gap_points", 1, "9.0"),
    ("C22", S + "/a1_new_secondary_producer/point_points", 1, "2.7"),
    ("C22", S + "/a1_new_secondary_producer/ci95_points/0", 1, "7.6"),
    ("C22", S + "/a1_new_secondary_producer/ci95_points/1", 1, "2.3"),
    ("C22", S + "/a1_new_secondary_producer/n", 1, "300"),
]
for ds, vals in {"nlu": ("3.2", "57.8", "61.0", "7.2", "13.4"), "trec_coarse": ("7.2", "70.4", "63.2", "14.8", "0.2"),
                 "trec_fine": ("4.2", "25.4", "21.2", "11.6", "3.2")}.items():
    base = S + f"/per_dataset_producer/{ds}"
    for key, shown in zip(("gap", "acc_lc", "acc_bm25", "ci95/0", "ci95/1"), vals):
        EXPECT.append(("C23", f"{base}/{key}", 1, shown))
    EXPECT.append(("C23", f"{base}/n", 1, "100"))
for cid, key, vals in [("C24", "new_discordant_aligned", ("12.5", "4.2", "20.6", "99")),
                       ("C24", "pooled_discordant_aligned", ("15.2", "8.3", "22.0", "168")),
                       ("C25", "pooled_concordant", ("0.4", "4.9", "5.5", "312")),
                       ("C25", "new_concordant", ("3.9", "9.7", "2.2", "201"))]:
    base = S + f"/mechanism_producer/{key}"
    for sub, shown in zip(("point", "ci95/0", "ci95/1", "n"), vals):
        EXPECT.append((cid, f"{base}/{sub}", 1, shown))
EXPECT += [
    ("C25", A1P + "/margin", 100, "5"),
    ("C26", S + "/second_implementation/validator_pooled/point", 1, "1.3"),
    ("C26", S + "/second_implementation/validator_pooled/ci95/0", 1, "3.0"),
    ("C26", S + "/second_implementation/validator_pooled/ci95/1", 1, "5.6"),
    ("C26", S + "/second_implementation/validator_new_discordant_aligned/point", 1, "11.5"),
    ("C26", S + "/second_implementation/validator_new_discordant_aligned/ci95/0", 1, "3.0"),
    ("C26", S + "/second_implementation/validator_new_discordant_aligned/ci95/1", 1, "20.0"),
    ("C26", S + "/second_implementation/checks", 1, "180"),
    ("C28", "results/rerun-a1.json#/identical_outputs", 1, "2,999"),
    ("C28", "results/rerun-a1.json#/calls", 1, "3,000"),
    ("C28", "results/rerun-a1.json#/identical_lenient_flags", 1, "3,000"),
    ("C29", "results/a1-window-check.json#/identical_of_120", 1, "120"),
]


M = "results/analysis-main.json#"
D = "results/diagnostic-mechanism.json#"
# Sealed 180-question run (C1 to C20), rounded half up as the sealed tables print them.
SEALED = [
    ("C1", M + "/primary/point", 100, "7.4"), ("C1", M + "/primary/ci95/0", 100, "0.6"),
    ("C1", M + "/primary/ci95/1", 100, "15.6"), ("C1", M + "/primary/n", 1, "180"),
    ("C2", M + "/primary/paper_table18_gap", 100, "9.0"),
    ("C5", M + "/mechanism/nn_discordant_aligned_gap/point", 100, "19.1"),
    ("C5", M + "/mechanism/nn_discordant_aligned_gap/ci95/0", 100, "7.2"),
    ("C5", M + "/mechanism/nn_discordant_aligned_gap/ci95/1", 100, "30.7"),
    ("C5", M + "/mechanism/nn_discordant_aligned_gap/n", 1, "69"),
    ("C7", M + "/mechanism/nn_concordant_gap/point", 100, "8.1"),
    ("C7", M + "/mechanism/nn_concordant_gap/ci95/0", 100, "2.2"),
    ("C7", M + "/mechanism/nn_concordant_gap/ci95/1", 100, "18.6"),
    ("C7", M + "/mechanism/nn_concordant_gap/n", 1, "111"),
]
for ds, vals in {"banking77": ("64.3", "70.5", "6.3", "5.3", "18.0", "80"),
                 "clinc150": ("57.2", "65.6", "8.4", "2.2", "19.4", "100")}.items():
    base = M + f"/datasets/{ds}/lenient_em"
    for key, shown in zip(("acc_lc", "acc_bm25", "gap/point", "gap/ci95/0", "gap/ci95/1", "n_questions"), vals):
        SEALED.append(("C4", f"{base}/{key}", 1 if key == "n_questions" else 100, shown))
    SEALED.append(("C8", f"{base}/gap/point", 100, vals[2]))
for ds, vals in {"banking77": ("28.8", "15.3", "43.5", "34"), "clinc150": ("9.7", "8.6", "28.0", "35")}.items():
    base = M + f"/datasets/{ds}/nn_discordant_aligned_gap"
    for key, shown in zip(("point", "ci95/0", "ci95/1", "n"), vals):
        SEALED.append(("C20", f"{base}/{key}", 1 if key == "n" else 100, shown))
for ds, vals in {"banking77": ("11.3", "10.0"), "clinc150": ("8.0", "12.0")}.items():
    for key, shown in zip(("flip_share_lc", "flip_share_bm25"), vals):
        SEALED.append(("C12", M + f"/datasets/{ds}/lenient_em/{key}", 100, shown))


R = "results/reanalysis-r1.json#"
H = R + "/heldout_discordant_99"
for sub, vals in (("only_bm25_match", ("63", "53.0", "43.5", "9.5", "0.6", "18.4")),
                  ("only_lc_match", ("36", "40.6", "58.3", "17.8", "33.9", "2.2"))):
    for key, shown in zip(("n", "acc_bm25", "acc_lc", "gap_bm25_minus_lc/point", "gap_bm25_minus_lc/ci95/0",
                           "gap_bm25_minus_lc/ci95/1"), vals):
        SEALED.append(("C31", f"{H}/{sub}/{key}", 1 if key == "n" else 100, shown))
SEALED += [
    ("C32", H + "/win_tie_loss_matched_arm/matched_arm_better", 1, "28"),
    ("C32", H + "/win_tie_loss_matched_arm/tied", 1, "63"),
    ("C32", H + "/win_tie_loss_matched_arm/matched_arm_worse", 1, "8"),
    ("C32", H + "/interaction_gap_only_bm25_minus_gap_only_lc/point", 100, "27.3"),
    ("C32", H + "/interaction_gap_only_bm25_minus_gap_only_lc/ci95/0", 100, "9.2"),
    ("C32", H + "/interaction_gap_only_bm25_minus_gap_only_lc/ci95/1", 100, "45.3"),
    ("C33", H + "/aligned_context_clustered/point", 100, "12.5"),
    ("C33", H + "/aligned_context_clustered/ci95/0", 100, "0.6"),
    ("C33", H + "/aligned_context_clustered/ci95/1", 100, "29.3"),
    ("C33", H + "/aligned_context_clustered/clusters", 1, "3"),
    ("C34", R + "/a1_new_300/question_level/point", 100, "2.7"),
    ("C34", R + "/a1_new_300/question_level/ci95/0", 100, "7.6"),
    ("C34", R + "/a1_new_300/question_level/ci95/1", 100, "2.3"),
    ("C34", R + "/a1_new_300/question_level/n", 1, "300"),
    ("C34", R + "/a1_new_300/context_clustered/ci95/0", 100, "9.1"),
    ("C34", R + "/a1_new_300/context_clustered/ci95/1", 100, "4.7"),
    ("C35", R + "/pool_heterogeneity_480/range/0", 100, "7.2"),
    ("C35", R + "/pool_heterogeneity_480/range/1", 100, "8.4"),
    ("C35", R + "/pool_heterogeneity_480/cochran_q", 1, "8.32"),
    ("C35", R + "/pool_heterogeneity_480/df", 1, "4"),
    ("C35", R + "/pool_heterogeneity_480/p_chi2", 1, "0.081"),
    ("C35", R + "/pool_heterogeneity_480/i_squared", 1, "0.52"),
]
O = R + "/oracle_router/a1_pooled_480"
for key, vals in (("headroom_in_sample_oracle", ("13.0", "10.4", "15.9")),
                  ("headroom_split_repeat_oracle", ("12.2", "9.5", "15.0")),
                  ("headroom_gold_label_match_router", ("2.3", "0.75", "3.9"))):
    for sub, shown in zip(("point", "ci95/0", "ci95/1"), vals):
        SEALED.append(("C36", f"{O}/{key}/{sub}", 100, shown))
SEALED += [("C36", O + "/acc_bm25", 100, "55.7"), ("C36", O + "/headroom_in_sample_oracle/n", 1, "480")]

# Amendment 2 (C37, C40 to C44), from the sealed analysis file
A2 = "results/analysis-a2-main.json#"
SEALED += [("C37", A2 + "/calls", 1, "1,980"), ("C37", A2 + "/call_errors", 1, "0"), ("C37", A2 + "/parse_rate", 100, "97.8"),
           ("C37", A2 + "/questions_complete", 1, "99")]
for cid, key, vals in (("C40", "removal", ("12.3", "6.3", "18.8", "4.2", "25.1", "99")),
                       ("C41", "insertion", ("2.2", "0.2", "5.1", "0.6", "6.8", "99"))):
    for sub, shown in zip(("point", "ci95/0", "ci95/1", "context_clustered/ci95/0", "context_clustered/ci95/1", "n"), vals):
        SEALED.append((cid, f"{A2}/contrasts/{key}/{sub}", 1 if sub == "n" else 100, shown))
    SEALED.append((cid, A2 + f"/contrasts/{key}/context_clustered/clusters", 1, "3"))
SEALED.append(("C41", A2 + "/margin", 100, "5"))
for key, vals in (("decoy_copy_near_minus_far", ("9.5", "4.4", "15.2")), ("removal_total", ("16.6", "9.9", "23.4")),
                  ("far_remove_vs_original", ("4.2", "7.3", "1.6"))):
    for sub, shown in zip(("point", "ci95/0", "ci95/1"), vals):
        SEALED.append(("C43", f"{A2}/contrasts/{key}/{sub}", 100, shown))
for key, shown in (("decoy_rate_near_remove", "16.0"), ("decoy_rate_far_remove", "6.5"), ("original_matched", "54.9"), ("near_remove", "38.4")):
    SEALED.append(("C43", f"{A2}/levels/{key}", 100, shown))
for key, shown in (("original_matched", "54.9"), ("far_remove", "50.7"), ("near_remove", "38.4"), ("original_unmatched", "42.4"),
                   ("far_insert", "44.0"), ("near_insert", "46.3")):
    SEALED.append(("C48", f"{A2}/levels/{key}", 100, shown))
for ds, vals in (("nlu", ("25.0", "10.8", "40.8", "24")), ("trec_coarse", ("10.3", "1.7", "20.6", "35")), ("trec_fine", ("6.5", "2.5", "16.0", "40"))):
    for sub, shown in zip(("point", "ci95/0", "ci95/1", "n"), vals):
        SEALED.append(("C44", f"{A2}/contrasts/removal/per_dataset/{ds}/{sub}", 1 if sub == "n" else 100, shown))
for arm, vals in (("bm25", ("14.6", "7.0", "22.9", "63")), ("lc", ("8.3", "1.7", "19.4", "36"))):
    for sub, shown in zip(("point", "ci95/0", "ci95/1", "n"), vals):
        SEALED.append(("C44", f"{A2}/by_arm/removal/{arm}/{sub}", 1 if sub == "n" else 100, shown))


def half_up(value, scale, shown):
    from decimal import ROUND_HALF_UP, Decimal
    v = abs(Decimal(repr(value)) * scale)
    if "," in shown:
        return f"{int(v.quantize(Decimal(1), rounding=ROUND_HALF_UP)):,}"
    places = Decimal(1) if "." not in shown else Decimal(1).scaleb(-len(shown.split(".")[1]))
    return str(v.quantize(places, rounding=ROUND_HALF_UP))


def shown_form(value, scale, shown):
    v = abs(value * scale)
    if "," in shown or shown.isdigit():
        return f"{int(round(v)):,}" if "," in shown else str(int(round(v)))
    return fmt(v, len(shown.split(".")[1]))


def check(claims):
    problems, checked = [], 0
    for c in claims.values():
        for ref in c["evidence"]:
            try:
                resolve(ref)
            except (KeyError, IndexError, ValueError) as e:
                problems.append(f"{c['id']}: pointer {ref} does not resolve ({e})")
    for cid, ref, scale, shown in EXPECT:
        value = resolve(ref)
        if shown is None:
            continue
        got = shown_form(value, scale, shown)
        checked += 1
        if got != shown:
            problems.append(f"{cid}: {ref} gives {got}, claim shows {shown}")
        if shown not in claims[cid]["text"]:
            problems.append(f"{cid}: {shown} not in the claim text")
        if shown not in [v.lstrip("+-").rstrip("%") for v in claims[cid]["display_values"]]:
            problems.append(f"{cid}: {shown} not in display_values")
    sealed_checked = 0
    for cid, ref, scale, shown in SEALED:
        got = half_up(resolve(ref), scale, shown)
        sealed_checked += 1
        if got != shown:
            problems.append(f"{cid}: {ref} gives {got}, claim shows {shown}")
        if shown not in claims[cid]["text"]:
            problems.append(f"{cid}: {shown} not in the claim text")
        if shown not in [v.lstrip("+-").rstrip("%") for v in claims[cid]["display_values"]]:
            problems.append(f"{cid}: {shown} not in display_values")
    sets = [resolve(S + f"/per_dataset_producer/{k}") for k in ("banking77", "clinc150", "nlu", "trec_coarse", "trec_fine")]
    total = sum(s["n"] for s in sets)
    for arm, shown in (("acc_lc", "54.6"), ("acc_bm25", "55.7")):
        got = half_up(sum(s[arm] * s["n"] for s in sets) / total, 1, shown)
        sealed_checked += 1
        if total != 480 or got != shown or shown + "%" not in claims["C30"]["display_values"] or shown not in claims["C30"]["text"]:
            problems.append(f"C30: {arm} over {total} questions gives {got}, claim shows {shown}")
    checked_note = f"{sealed_checked} sealed-run and pooled numbers recomputed, "
    if abs(resolve(A1P + "/primary/point") * 100 - resolve(S + "/a1_pooled_primary_producer/point_points")) > 0.01:
        problems.append("C21: analysis file and summary disagree on the pooled gap")
    v = json.load(open(os.path.join(PKG, "results", "main-a1-sealedparse-validation.json")))
    r = json.load(open(os.path.join(PKG, "results", "rerun-a1-sealedparse-validation.json")))
    for name, rec in (("main", v), ("rerun", r)):
        if rec["passed"] is not True or len(rec["checks"]) != 180 or sum(t["rejected"] for t in rec["corruption_tests"]) != 15:
            problems.append(f"C27: {name} sealed-parse record does not show 180 checks passed and 15 of 15 rejected")
    if json.load(open(os.path.join(PKG, "results", "main-a1-validation.json")))["passed"] is not False:
        problems.append("C26: strict-parse record is expected to fail")
    an2 = json.load(open(os.path.join(PKG, "results", "analysis-a2-main.json")))
    if not an2["verdict"].startswith("(b)") or "(b)" not in claims["C42"]["text"]:
        problems.append("C42: the sealed reading in the analysis file is not the one the claim states")
    v2 = json.load(open(os.path.join(PKG, "results", "a2-main-r2-validation.json")))
    n_ok, n_rej = sum(c["ok"] for c in v2["checks"]), sum(t["rejected"] for t in v2["corruption_tests"])
    sealed_checked += 2
    if v2["passed"] is not True or f"{n_ok} of {len(v2['checks'])} checks" not in claims["C45"]["text"] \
            or f"{n_rej} of {len(v2['corruption_tests'])} planted corruptions" not in claims["C45"]["text"]:
        problems.append(f"C45: validation record shows {n_ok} of {len(v2['checks'])} checks and {n_rej} rejected")
    rr = json.load(open(os.path.join(PKG, "results", "rerun-a2.json")))
    v2r = json.load(open(os.path.join(PKG, "results", "a2-rerun-validation.json")))
    sealed_checked += 1
    if rr["matched"] is not True or v2r["passed"] is not True or not rr["reading_rerun"].startswith("(b)") \
            or f"{rr['identical_outputs']:,} of {rr['calls']:,} identical outputs" not in claims["C46"]["text"]:
        problems.append(f"C46: rerun record shows {rr['identical_outputs']} of {rr['calls']}, matched {rr['matched']}")
    uf = json.load(open(os.path.join(PKG, "results", "upstream-fidelity.json")))
    t = uf["totals"]
    want = [f"{t['lc']['prompts_equal']} of {t['lc']['prompts_compared']} long-context",
            f"{t['bm25']['prompts_equal']} of {t['bm25']['prompts_compared']} BM25",
            f"{t['lc']['system_equal'] + t['bm25']['system_equal']:,} of {t['lc']['questions_sent'] + t['bm25']['questions_sent']:,} calls",
            f"{t['bm25']['top1_equal']} of {t['bm25']['top1_compared']} questions"]
    sealed_checked += 4
    if uf["passed"] is not True or not all(c["rejected"] for c in uf["negative_controls"]) or len(uf["negative_controls"]) != 3:
        problems.append("C47: upstream fidelity record did not pass or a negative control was not rejected")
    problems += [f"C47: '{w}' not in the claim text" for w in want if w not in claims["C47"]["text"]]
    return problems, f"{checked_note}{checked} amendment numbers recomputed"


# Each planted value is a real wrong number (not a rounding variant of the right one).
CORRUPTIONS = [("C4", "64.3", "66.3"), ("C24", "12.5", "14.5"), ("C31", "53.0", "51.0"), ("C33", "29.3", "26.3"),
               ("C35", "8.32", "6.32"), ("C36", "13.0", "11.0"), ("C30", "54.6", "56.4"), ("C1", "15.6", "13.6"),
               ("C40", "12.3", "14.3"), ("C41", "+5.1", "+7.1"), ("C43", "9.5", "7.5"), ("C47", "500 of 500", "498 of 500"),
               ("C46", "1,980 of 1,980", "1,978 of 1,980")]


def corruption_tests(claims):
    import copy
    results = []
    for cid, right, wrong in CORRUPTIONS:
        bad = copy.deepcopy(claims)
        bad[cid]["text"] = bad[cid]["text"].replace(right, wrong)
        bad[cid]["display_values"] = [v.replace(right, wrong) for v in bad[cid]["display_values"]]
        problems, _ = check(bad)
        results.append({"claim": cid, "planted": f"{wrong} for {right}", "rejected": bool(problems)})
    bad = copy.deepcopy(claims)
    bad["C31"]["evidence"][0] = bad["C31"]["evidence"][0] + "_missing"
    results.append({"claim": "C31", "planted": "evidence pointer to a missing key", "rejected": bool(check(bad)[0])})
    return results


def main():
    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    problems, note = check(claims)
    for p in problems:
        print("FAIL", p)
    print("claim check", "FAIL" if problems else f"PASS ({len(claims)} claims, every pointer resolves, {note})")
    if "--corruptions" in sys.argv and not problems:
        tests = corruption_tests(claims)
        for t in tests:
            print("corruption", t["claim"], t["planted"], "rejected" if t["rejected"] else "NOT REJECTED")
        print(f"corruption tests: {sum(t['rejected'] for t in tests)} of {len(tests)} rejected")
        problems = [t for t in tests if not t["rejected"]]
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
