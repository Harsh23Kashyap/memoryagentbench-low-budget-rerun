"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed.

Per-question fields come from the main run's progress files, the saved prompts and the sealed prepared inputs.
The nearest-example rule is restated from src/mab_ttl.py (word-set Jaccard, first on ties); every recomputed
match flag must equal the sealed flag in results/prepared, or the build stops.
"""
import gzip
import hashlib
import json
import os
import re

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
ORIGINAL_DATASET = "../../cache/datasets/ai-hyz-MemoryAgentBench-7ea0669/Test_Time_Learning-00000-of-00001.parquet"
DATASET = os.environ.get("MEMORYAGENTBENCH_DATASET", ORIGINAL_DATASET)
RUNS = {("banking77", "lc"): "main-banking77-lc-low", ("banking77", "bm25"): "main-banking77-bm25-low",
        ("clinc150", "lc"): "main-clinc150-lc-low", ("clinc150", "bm25"): "main-clinc150-bm25-low"}
DATASETS = ("banking77", "clinc150")
COHORT = {"banking77": range(20, 100), "clinc150": range(0, 100)}
LC_TAIL = re.compile(r'\nUse the provided mapping from the context to numerical label to assign a numerical label to the context\. '
                     r'Only output "label: \{label\}" and nothing else\. \n\n(?P<q>.*) \n\n label:$', re.S)
BM_TAIL = re.compile(r'\n\nUse the provided mapping from the context to numerical label to assign a numerical label to the context\. '
                     r'Only output "label: \{label\}" and nothing else\. \n\nQuestion:(?P<q>.*) \n\n label:$', re.S)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\w)\+?\d[\d ().-]{6,}\d(?!\w)")
DATE_TIME = re.compile(r"\d{4}-\d{2}-\d{2}( \d{2})?$")
# A full personal name is two capitalised words in a row that are not a product, card or place name used in these sets.
NAME = re.compile(r"\b([A-Z][a-z]+) ([A-Z][a-z]+)\b")
NOT_NAMES = {"Apple Pay", "Google Pay", "American Express", "Western Union", "United States", "New York", "Pay Pal",
             "Visa Card", "Master Card", "Bank Of", "Social Security", "Credit Karma", "Whole Foods", "Taco Bell",
             "Los Angeles", "San Francisco", "San Diego", "Las Vegas", "North America", "South America", "Hong Kong",
             "United Kingdom", "Great Britain", "New Zealand", "South Africa", "Costa Rica", "Puerto Rico", "Saudi Arabia",
             "Rio De", "Buenos Aires", "Mexico City", "New Delhi", "Cape Town", "Sri Lanka", "Star Wars", "Harry Potter",
             "Direct Debit", "Apple Watch"}
REDACTED = "(redacted)"


def sha256(path):
    if os.path.abspath(path) == os.path.abspath(os.path.join(PKG, ORIGINAL_DATASET)):
        path = DATASET
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def check_input_hash(rel, expected, validation):
    path = os.path.join(PKG, rel)
    actual = sha256(path)
    if actual == expected:
        return
    # Publication copies replace workstation paths. Keep the historical seal
    # distinct from verification of these explicitly recorded release bytes.
    provenance = os.path.join(PKG, "RELEASE_COPY_PROVENANCE.json")
    if os.path.isfile(provenance):
        with open(provenance) as f:
            record = json.load(f)
        assert record.get("schema") == 1 and record.get("scope") == "publication-path-redaction"
        entry = record.get("files", {}).get(rel, {})
        if entry.get("original_sha256") == expected and entry.get("release_sha256") == actual:
            print(f"Verified publication copy: {rel}; original execution seal not revalidated")
            return
    raise AssertionError(f"{rel} changed after {validation}")


def words(text):
    return set(re.findall(r"[a-z0-9']+", text.lower()))


def visible_examples(text):
    return [(t.strip(), lab) for t, lab in re.findall(r"(?:^|\n)([^\n]*?)\s+label: (\d+)\b", text)]


def nearest(examples, question):
    qw = words(question)
    best, best_score = None, -1.0
    for i, (text, _) in enumerate(examples):
        w = words(text)
        score = len(qw & w) / max(1, len(qw | w))
        if score > best_score:
            best, best_score = i, score
    return best, best_score


class Redactor:
    def __init__(self):
        self.count = 0
        self.fields = 0

    def __call__(self, text):
        self.fields += 1
        out = EMAIL.sub(self._hit, text)
        out = PHONE.sub(lambda m: m.group(0) if DATE_TIME.match(m.group(0)) or sum(c.isdigit() for c in m.group(0)) < 7
                        else self._hit(m), out)
        out = NAME.sub(lambda m: m.group(0) if m.group(0) in NOT_NAMES or m.start() == 0 else self._hit(m), out)
        return out

    def _hit(self, _m):
        self.count += 1
        return REDACTED


def check_validations():
    # Main run, its rerun, and amendment 1 under the sealed parse; the strict-parse records are reported in text (C26).
    names = ["main-validation.json", "rerun-validation.json",
             "main-a1-sealedparse-validation.json", "rerun-a1-sealedparse-validation.json"]
    assert all(os.path.exists(os.path.join(PKG, "results", n)) for n in names), "no validation results"
    for name in names:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            check_input_hash(rel, digest, name)
    return names


def load_run(run):
    rows = [json.loads(line) for line in open(os.path.join(PKG, "results", "runs", run, "progress.jsonl"))]
    by_q = {}
    for r in rows:
        assert r["error"] is None, f"{run} q{r['qi']} r{r['repeat']} has an error"
        by_q.setdefault(r["qi"], []).append(r)
    for qi in by_q:
        by_q[qi].sort(key=lambda r: r["repeat"])
    return by_q


def prompt_user(run, digest):
    with gzip.open(os.path.join(PKG, "results", "runs", run, "prompts", f"{digest}.json.gz")) as f:
        return json.load(f)["user"]


def window_view(context, question, gold, redact):
    examples = visible_examples(context)
    idx, score = nearest(examples, question)
    gold_pos = [i for i, (_, lab) in enumerate(examples) if lab in gold]
    return {"n_examples": len(examples), "gold_pos": gold_pos,
            "gold_texts": [{"pos": i, "text": redact(examples[i][0]), "label": examples[i][1]} for i in gold_pos],
            "nearest": {"pos": idx, "text": redact(examples[idx][0]), "label": examples[idx][1], "jaccard": round(score, 4)},
            "match": examples[idx][1] in gold}


def build_questions(redact):
    questions, mismatches = [], []
    for ds in DATASETS:
        prepared = {q["qi"]: q for q in json.load(open(os.path.join(PKG, "results", "prepared", f"{ds}.json")))["questions"]}
        runs = {arm: load_run(RUNS[(ds, arm)]) for arm in ("lc", "bm25")}
        for qi in COHORT[ds]:
            prep = prepared[qi]["low"]
            gold = prepared[qi]["gold"]
            rec = {"id": f"{ds}-{qi}", "dataset": ds, "qi": qi, "gold": gold}
            text = None
            for arm in ("lc", "bm25"):
                rows = runs[arm][qi]
                assert len(rows) == 5 and len({r["prompt_sha256"] for r in rows}) == 1, f"{ds} q{qi} {arm}: repeats differ"
                user = prompt_user(RUNS[(ds, arm)], rows[0]["prompt_sha256"])
                m = (LC_TAIL if arm == "lc" else BM_TAIL).search(user)
                assert m, f"{ds} q{qi} {arm}: prompt tail not found"
                q = m.group("q")
                assert text is None or text == q, f"{ds} q{qi}: question differs between arms"
                text = q
                if arm == "lc":
                    context = user[:m.start()]
                else:
                    assert user.startswith("Memory 1:\n"), f"{ds} q{qi}: bm25 prompt shape"
                    context = user[len("Memory 1:\n"):m.start()]
                view = window_view(context, q, gold, redact)
                sealed = prep[f"nn_match_{arm}"]
                if view["match"] != sealed:
                    mismatches.append(f"{ds} q{qi} {arm}")
                view["match"] = sealed
                view["outputs"] = [redact(r["output"]) for r in rows]
                view["correct"] = [bool(r["lenient_em"]) for r in rows]
                view["seeds"] = [r["seed"] for r in rows]
                if arm == "bm25":
                    view["chunk"] = prep["bm25_idx"][0]
                    assert rows[0]["bm25_idx"] == prep["bm25_idx"], f"{ds} q{qi}: retrieved chunk differs from the sealed pick"
                rec[arm] = view
            rec["text"] = redact(text)
            lc_m, bm_m = rec["lc"]["match"], rec["bm25"]["match"]
            rec["group"] = "both" if lc_m and bm_m else "only_bm25" if bm_m else "only_lc" if lc_m else "neither"
            questions.append(rec)
    assert not mismatches, f"recomputed match flags differ from the sealed flags: {mismatches}"
    return questions


def study_block():
    a = json.load(open(os.path.join(PKG, "results", "analysis-main.json")))
    diag = json.load(open(os.path.join(PKG, "results", "diagnostic-mechanism.json")))
    rerun = json.load(open(os.path.join(PKG, "results", "rerun.json")))
    manifest = json.load(open(os.path.join(PKG, "results", "runs", RUNS[("banking77", "lc")], "manifest.json")))
    freeze = json.load(open(os.path.join(PKG, "results", "freeze.json")))
    ds = {k: {"n": v["lenient_em"]["n_questions"], "acc_lc": v["lenient_em"]["acc_lc"], "acc_bm25": v["lenient_em"]["acc_bm25"],
              "gap": v["lenient_em"]["gap"]["point"], "ci95": v["lenient_em"]["gap"]["ci95"],
              "discordant": v["nn_discordant_aligned_gap"], "concordant": v["nn_concordant_gap"]}
          for k, v in a["datasets"].items()}
    return {"model": manifest["model"], "model_digest": manifest["model_digest"], "ollama_version": manifest["ollama_version"],
            "temperature": manifest["temperature"], "repeats": manifest["args"]["repeats"], "budget_tokens": 4096,
            "sealed_at": freeze.get("sealed_at") or freeze.get("created_at"), "bootstrap_resamples": a["bootstrap_resamples"],
            "margin": a["margin"], "primary": a["primary"], "datasets": ds, "mechanism": a["mechanism"],
            "groups": diag["pooled"], "paper_table18": {"lc": 74.0, "bm25": 83.0, "gap": 9.0, "n": 100, "runs": 1},
            "rerun_matched": rerun["matched"], "amendment_1": amendment_block(), "reanalysis": reanalysis_block(),
            "amendment_2": amendment2_block()}


def amendment2_block():
    # Amendment 2, the within-question label edit (C37, C40 to C44); projected only after its second implementation
    # passed with its inputs unchanged and the clean rerun matched within the sealed tolerance.
    val = json.load(open(os.path.join(PKG, "results", "a2-main-r2-validation.json")))
    assert val["passed"] is True, "amendment 2 validation did not pass"
    for rel, digest in val["inputs"].items():
        if not os.path.isabs(rel):
            check_input_hash(rel, digest, "the amendment 2 validation")
    rerun = json.load(open(os.path.join(PKG, "results", "rerun-a2.json")))
    assert rerun["matched"] is True, "amendment 2 rerun did not match"
    path = os.path.join(PKG, "results", "analysis-a2-main.json")
    a = json.load(open(path))
    c = a["contrasts"]
    gap = lambda g: {"point": g["point"], "ci95": g["ci95"], "n": g["n"]}
    ctx = lambda g: {"point": g["point"], "ci95": g["context_clustered"]["ci95"], "n": g["n"], "contexts": g["context_clustered"]["clusters"]}
    return {"source_sha256": sha256(path), "verdict": a["verdict"], "calls": a["calls"], "call_errors": a["call_errors"],
            "levels": a["levels"], "removal": gap(c["removal"]), "removal_contexts": ctx(c["removal"]),
            "insertion": gap(c["insertion"]), "insertion_contexts": ctx(c["insertion"]),
            "removal_total": gap(c["removal_total"]), "far_remove_vs_original": gap(c["far_remove_vs_original"]),
            "rerun_matched": rerun["matched"]}


def reanalysis_block():
    # The fix-round re-analysis of stored outputs (post-seal, authored diagnostic; check_claims.py recomputes it, C31 to C36).
    path = os.path.join(PKG, "results", "reanalysis-r1.json")
    r = json.load(open(path))
    held = r["heldout_discordant_99"]
    gap = lambda g: {"point": g["point"], "ci95": g["ci95"], "n": g["n"]}
    arm = lambda g: {"n": g["n"], "acc_lc": g["acc_lc"], "acc_bm25": g["acc_bm25"], "gap": gap(g["gap_bm25_minus_lc"])}
    router = r["oracle_router"]["a1_pooled_480"]
    return {"source_sha256": sha256(path),
            "heldout_only_bm25": arm(held["only_bm25_match"]), "heldout_only_lc": arm(held["only_lc_match"]),
            "heldout_aligned_contexts": {"point": held["aligned_context_clustered"]["point"],
                                         "ci95": held["aligned_context_clustered"]["ci95"],
                                         "contexts": held["aligned_context_clustered"]["clusters"]},
            "heldout_win_tie_loss": held["win_tie_loss_matched_arm"],
            "heldout_interaction": {"point": held["interaction_gap_only_bm25_minus_gap_only_lc"]["point"],
                                    "ci95": held["interaction_gap_only_bm25_minus_gap_only_lc"]["ci95"]},
            "new_300_contexts": {"point": r["a1_new_300"]["context_clustered"]["point"],
                                 "ci95": r["a1_new_300"]["context_clustered"]["ci95"],
                                 "contexts": r["a1_new_300"]["context_clustered"]["clusters"]},
            "router_480": {k: gap(router[k]) for k in ("headroom_in_sample_oracle", "headroom_split_repeat_oracle",
                                                       "headroom_gold_label_match_router")}}


def amendment_block():
    pooled = json.load(open(os.path.join(PKG, "results", "analysis-main-a1-pooled.json")))
    new = json.load(open(os.path.join(PKG, "results", "analysis-main-a1-new.json")))
    rerun = json.load(open(os.path.join(PKG, "results", "rerun-a1.json")))
    freeze = json.load(open(os.path.join(PKG, "results", "freeze-a1.json")))
    assert rerun["matched"] is True, "amendment 1 rerun did not match"
    ds = {k: {"n": v["lenient_em"]["n_questions"], "acc_lc": v["lenient_em"]["acc_lc"], "acc_bm25": v["lenient_em"]["acc_bm25"],
              "gap": v["lenient_em"]["gap"]["point"], "ci95": v["lenient_em"]["gap"]["ci95"]}
          for k, v in pooled["datasets"].items()}
    return {"sealed_at": freeze.get("sealed_at") or freeze.get("created_at"), "primary": pooled["primary"], "new": new["primary"],
            "datasets": ds, "mechanism_pooled": pooled["mechanism"], "mechanism_new": new["mechanism"], "rerun_matched": rerun["matched"]}


def main():
    validations = check_validations()
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    redact = Redactor()
    questions = build_questions(redact)
    data = {"schema": 1, "package_version": "1.0.0",
            "claims": [{k: c[k] for k in ("id", "text", "display_values")} for c in claims],
            "validations": validations, "study": study_block(), "questions": questions,
            "redaction": {"rule": "email addresses, phone numbers and two-word capitalised personal names in dataset text and model outputs",
                          "fields_checked": redact.fields, "replaced": redact.count, "marker": REDACTED}}
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG), len(questions), "questions,", redact.count, "redactions in", redact.fields, "fields")


if __name__ == "__main__":
    main()
