import os
import sys

import pytest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, os.path.join(PKG, "scripts"))

import mab_ttl as m  # noqa: E402
import analyze  # noqa: E402
import run_arm  # noqa: E402


def test_strict_metric_rejects_label_prefix_as_upstream_readme_says():
    assert m.strict_em("label: 28", ["28"]) is False
    assert m.strict_em("28", ["28"]) is True
    assert m.strict_em("28\nlabel: 3", ["28"]) is True


def test_lenient_metric_accepts_both_forms_on_first_line_only():
    assert m.lenient_em("label: 28", ["28"])
    assert m.lenient_em(" 28", ["28"])
    assert not m.lenient_em("label: 280", ["28"])
    assert not m.lenient_em("I think\nlabel: 28", ["28"])
    assert m.label_parse("Label:7 extra") == "7"


def test_visible_examples_handles_space_joined_labels():
    text = "Preamble: \nWhere is my card? label: 3\n\nCard declined. label: 12\n\nHow do I top up?\nlabel: 3"
    ex = m.visible_examples(text)
    assert [lab for _, lab in ex] == ["3", "12", "3"]
    assert m.nearest_example_label(text, "my card was declined") == "12"


def test_label_support_counts_gold_only():
    assert m.label_support("a label: 3\n\nb label: 30\n\nc label: 3", ["3"]) == (2, 3, 2)


def test_lc_context_keeps_the_tail_within_budget():
    chunks = [f"example number {i}. label: {i % 7}" for i in range(400)]
    ctx = m.lc_context(chunks, 256)
    assert m.n_tokens(ctx) <= 256
    assert ctx.endswith("I will answer the question you ask.")
    assert "label: 399" not in ctx and "example number 399" in ctx


def test_bm25_ranks_overlapping_doc_first():
    idx = m.BM25Index(["card declined at shop", "top up failed", "exchange rate question", "pin blocked"])
    top, scores = idx.top("why was my card declined", 2)
    assert top[0] == 0 and scores[0] >= scores[1]


def test_prompts_match_upstream_templates():
    p, msg = m.rag_prompt(["chunk A"], "Q?")
    assert p == "Memory 1:\nchunk A\n\n" + msg
    assert msg.endswith("\n\nQuestion:Q? \n\n label:")
    assert m.lc_prompt("CTX", "Q?").startswith("CTX\nUse the provided mapping")


def test_seeds_are_distinct_per_question_and_repeat():
    seeds = {run_arm.seed_for(q, r) for q in range(100) for r in range(5)}
    assert len(seeds) == 500


def test_runner_refuses_an_existing_output_directory():
    os.makedirs(os.path.join(PKG, "results", "dev", "baseline-lc-low"), exist_ok=True)
    with pytest.raises(FileExistsError):
        run_arm.main(["--dataset", "banking77", "--arm", "lc", "--budget", "low", "--qi", "0-1",
                      "--repeats", "1", "--out", "baseline-lc-low", "--dev"])


def test_runner_refuses_a_broken_seal(monkeypatch):
    monkeypatch.setattr(run_arm.integrity, "check_seal", lambda pkg: ["changed: src/mab_ttl.py"])
    monkeypatch.setattr(run_arm.os.path, "exists", lambda p: True)
    with pytest.raises(SystemExit, match="seal broken"):
        run_arm.main(["--dataset", "banking77", "--arm", "lc", "--budget", "low", "--qi", "0-1",
                      "--repeats", "1", "--out", "never-created"])


def test_classify_uses_margin_and_zero():
    assert analyze.classify([0.01, 0.2]).startswith("bm25 better")
    assert analyze.classify([-0.04, 0.03]).startswith("tie")
    assert analyze.classify([-0.2, -0.01]).startswith("long context better")
    assert analyze.classify([-0.1, 0.2]) == "inconclusive"
    assert analyze.classify([2.7e-18, 0.5]) == "inconclusive"


def test_stratified_bootstrap_point_and_interval():
    res = analyze.stratified_bootstrap([[1.0] * 10, [0.0] * 10], b=500)
    assert res["point"] == 0.5 and res["ci95"] == [0.5, 0.5] and res["n"] == 20
