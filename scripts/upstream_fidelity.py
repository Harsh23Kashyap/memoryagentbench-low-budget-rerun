"""Fidelity check against the upstream MemoryAgentBench code with the model call stubbed (post-seal diagnostic).

Runs the released pipeline itself (private/repo/MemoryAgentBench at commit 538026089d1a, MIT): ConversationCreator
(loader, NLTK chunker, query templates), initialization.initialize_and_memorize_agent (memorize loop) and
AgentWrapper.send_message for the long-context agent and the BM25 RAG agent, with langchain_community's
BM25Retriever. Only three things are replaced:
  - the OpenAI client: a stub records the messages and returns a fixed reply, so no API key or network is used;
  - the Hugging Face download: load_dataset returns the local copy of the same split (sha256 checked);
  - the wall-clock time stamp in the memorize template: the fixed stamp the study uses.
torch and transformers are stubbed because agent.py imports them but neither agent here uses them.

For every question 0 to 99 of the five Test-Time Learning sets it compares, per agent, the upstream user message
with the study's prompt (sha256 in the run files; text from each run's prompts/ folder when the hashes differ), the
upstream system message with the study's, and the upstream BM25 top-1 chunk with the study's (results/prepared).
Budget mapping (the study's low budget, PROTOCOL.md): long context input_length_limit 4,116 with buffer_length 0
and generation_max_length 20, so the upstream tail truncation keeps 4,096 tokens; BM25 retrieve_num 1 with the
released RAG config's input_length_limit 300,000 and buffer_length 15,000 (no chunk is rotated out).

Usage (scratch venv outside environment/, see FINDINGS.md): python scripts/upstream_fidelity.py
Writes results/upstream-fidelity.json (refuses to overwrite). Working files go to /tmp/s280-upstream/work.
"""
import gzip
import hashlib
import json
import os
import sys
import types

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.join(PKG, "private", "repo", "MemoryAgentBench")
CACHE = "../../cache"
PARQUET = os.path.join(CACHE, "datasets", "ai-hyz-MemoryAgentBench-7ea0669", "Test_Time_Learning-00000-of-00001.parquet")
PARQUET_SHA256 = "5338753be48f925d03318eed66117286e3489025fabe050a547bd086cd7d79c0"
FIXED_TIMESTAMP = "2026-01-01 00:00:00"
WORK = "/tmp/s280-upstream/work"
OUT = os.environ.get("S280_FIDELITY_OUT") or os.path.join(PKG, "results", "upstream-fidelity.json")  # override for a dry run
DATASETS = {"banking77": ("ICL_banking77.yaml", "main-banking77"), "clinc150": ("ICL_clinic150.yaml", "main-clinc150"),
            "nlu": ("ICL_nlu.yaml", "main-a1-nlu"), "trec_coarse": ("ICL_trec_coarse.yaml", "main-a1-trec_coarse"),
            "trec_fine": ("ICL_trec_fine.yaml", "main-a1-trec_fine")}
SYSTEM_STUDY = "You are a helpful assistant that can read the context and memorize it for future retrieval."
AGENTS = {
    "lc": {"agent_name": "Long_context_agent_gpt-4o-mini", "model": "gpt-4o-mini", "temperature": 0.7,
           "input_length_limit": 4116, "buffer_length": 0, "output_dir": os.path.join(WORK, "outputs")},
    "bm25": {"agent_name": "rag_bm25", "model": "gpt-4o-mini", "temperature": 0.7, "input_length_limit": 300000,
             "buffer_length": 15000, "retrieve_num": 1, "output_dir": os.path.join(WORK, "outputs")},
}


def sha(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()


class _Stub:
    def __init__(self, *a, **k):
        pass


def install_stubs(captured):
    for name in ("torch", "transformers"):
        mod = types.ModuleType(name)
        for attr in ("BitsAndBytesConfig", "AutoTokenizer", "AutoModelForCausalLM", "LlamaConfig", "Tensor", "Generator"):
            setattr(mod, attr, _Stub)
        sys.modules[name] = mod

    class _Completions:
        def create(self, **kw):
            captured.append(kw["messages"])
            msg = types.SimpleNamespace(content="label: 0")
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)],
                                         usage=types.SimpleNamespace(prompt_tokens=0, completion_tokens=0))

    class OpenAI:
        def __init__(self, *a, **k):
            self.chat = types.SimpleNamespace(completions=_Completions())

    openai = types.ModuleType("openai")
    openai.OpenAI = OpenAI
    openai.AzureOpenAI = OpenAI
    sys.modules["openai"] = openai


def study_prompts(run_dir):
    """qi -> (prompt sha256, path to the stored prompt text or None) from one run directory."""
    out = {}
    with open(os.path.join(run_dir, "progress.jsonl")) as f:
        for line in f:
            r = json.loads(line)
            out.setdefault(r["qi"], r["prompt_sha256"])
    return out


def study_prompt_text(run_dir, psha):
    pdir = os.path.join(run_dir, "prompts")
    for name in (f"{psha}.json.gz", f"{psha}.txt.gz", f"{psha}.txt", f"{psha}.json"):
        p = os.path.join(pdir, name)
        if os.path.exists(p):
            raw = gzip.open(p).read() if p.endswith(".gz") else open(p, "rb").read()
            try:
                obj = json.loads(raw)
                return obj.get("user") or obj.get("prompt")
            except ValueError:
                return raw.decode()
    return None


def first_diff(a, b):
    n = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return {"index": n, "upstream": a[max(0, n - 60):n + 60], "study": b[max(0, n - 60):n + 60],
            "upstream_len": len(a), "study_len": len(b)}


def main():
    if os.path.exists(OUT):
        raise SystemExit(f"{OUT} exists; not overwritten")
    if sha(open(PARQUET, "rb").read()) != PARQUET_SHA256:
        raise SystemExit("parquet sha256 differs from the sealed one")
    os.makedirs(WORK, exist_ok=True)
    os.chdir(WORK)
    os.environ.setdefault("TIKTOKEN_CACHE_DIR", os.path.join(CACHE, "tiktoken"))
    os.environ["NLTK_DATA"] = os.path.join(CACHE, "nltk_data")
    for k in ("OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY"):
        os.environ.pop(k, None)
    os.environ["HF_DATASETS_OFFLINE"] = "1"
    os.environ["HF_HOME"] = os.path.join(WORK, "hf")
    import datasets  # before the stubs: datasets probes for a real torch at import
    captured = []
    sys.path.insert(0, REPO)

    import nltk
    nltk.data.path.insert(0, os.path.join(CACHE, "nltk_data"))
    import yaml
    import langchain_community
    import langchain_core
    import rank_bm25  # noqa: F401
    from importlib.metadata import version
    from langchain_community.retrievers import BM25Retriever
    install_stubs(captured)
    import utils.eval_data_utils as edu
    import agent as upstream_agent
    import initialization
    from conversation_creator import ConversationCreator
    for name in ("torch", "transformers"):  # stubs only for agent.py's import; datasets must not see them later
        sys.modules.pop(name, None)

    edu.load_dataset = lambda name, split, revision=None: datasets.Dataset.from_parquet(PARQUET)
    upstream_agent.time = types.SimpleNamespace(strftime=lambda *a: FIXED_TIMESTAMP, time=__import__("time").time)
    picked = []
    orig = BM25Retriever.get_relevant_documents

    def recording(self, query, *a, **k):
        docs = orig(self, query, *a, **k)
        picked.append([d.metadata["chunk"] for d in docs])
        return docs
    BM25Retriever.get_relevant_documents = recording

    report = {"label": "upstream fidelity, post-seal diagnostic (not a sealed test)",
              "upstream_commit": "538026089d1a8a8eff05121d0db89b388f360eba",
              "versions": {p: version(p) for p in ("langchain-community", "langchain-core", "rank-bm25", "tiktoken", "nltk", "numpy", "datasets")},
              "replaced": ["OpenAI client (stub records messages)", "Hugging Face download (local parquet, sha256 checked)",
                           "memorize time stamp (fixed)", "torch and transformers imports (unused by these agents)"],
              "budget_mapping": {k: {x: v[x] for x in v if x not in ("output_dir",)} for k, v in AGENTS.items()},
              "datasets": {}}

    def run_dataset(ds, tamper=None):
        cfg, run_prefix = DATASETS[ds]
        dcfg = yaml.safe_load(open(os.path.join(REPO, "configs", "data_conf", "Test_Time_Learning", "ICL", cfg)))
        prepared = json.load(open(os.path.join(PKG, "results", "prepared", f"{ds}.json")))
        rep = {"sub_dataset": dcfg["sub_dataset"], "chunk_size": dcfg["chunk_size"]}
        for arm, acfg in AGENTS.items():
            acfg = dict(acfg)
            cc = ConversationCreator(acfg, dcfg)
            chunks = cc.get_chunks()
            qa = cc.get_query_and_answers()
            assert len(chunks) == 1 and len(qa) == 1, "one context per Test-Time Learning set"
            save = os.path.join(WORK, "agents", ds, arm)
            ag = initialization.initialize_and_memorize_agent(acfg, dcfg, save, chunks[0], 0, 1)
            run_dir = os.path.join(PKG, "results", "runs", f"{run_prefix}-{arm}-low")
            study = study_prompts(run_dir)
            n0 = len(captured)
            p0 = len(picked)
            for qi, (query, answer, _id) in enumerate(qa[0]):
                if qi >= 100:
                    break
                ag.send_message(query, memorizing=False, query_id=qi, context_id=0)
            msgs = captured[n0:]
            res = {"n_chunks_upstream": len(chunks[0]), "n_chunks_study": prepared["n_chunks"], "questions_sent": len(msgs),
                   "system_equal": sum(m[0]["role"] == "system" and m[0]["content"] == SYSTEM_STUDY for m in msgs),
                   "compared_with_run": os.path.relpath(run_dir, PKG), "prompts_compared": 0, "prompts_equal": 0,
                   "prompt_differences": []}
            for qi, m in enumerate(msgs):
                user = m[-1]["content"]
                if tamper == "one_char" and qi == max(study):
                    user = user[:-1] + ("X" if user[-1] != "X" else "Y")
                if qi in study:
                    res["prompts_compared"] += 1
                    if sha(user) == study[qi]:
                        res["prompts_equal"] += 1
                    elif len(res["prompt_differences"]) < 5:
                        txt = study_prompt_text(run_dir, study[qi])
                        res["prompt_differences"].append({"qi": qi, **(first_diff(user, txt) if txt else {"study_text": "not stored"})})
            if arm == "bm25":
                ups = picked[p0:]
                ours = [q["low"]["bm25_idx"] for q in prepared["questions"][:100]]
                res["top1_compared"] = len(ups)
                res["top1_equal"] = sum(u[:1] == o[:1] for u, o in zip(ups, ours))
                res["top1_differ_on"] = [qi for qi, (u, o) in enumerate(zip(ups, ours)) if u[:1] != o[:1]]
            rep[arm] = res
        return rep

    for ds in DATASETS:
        rep = report["datasets"][ds] = run_dataset(ds)
        print(ds, {a: (rep[a]["prompts_equal"], rep[a]["prompts_compared"], rep[a].get("top1_equal")) for a in AGENTS}, flush=True)
    tot = {a: {"prompts_equal": sum(r[a]["prompts_equal"] for r in report["datasets"].values()),
               "prompts_compared": sum(r[a]["prompts_compared"] for r in report["datasets"].values()),
               "system_equal": sum(r[a]["system_equal"] for r in report["datasets"].values()),
               "questions_sent": sum(r[a]["questions_sent"] for r in report["datasets"].values())} for a in AGENTS}
    tot["bm25"]["top1_equal"] = sum(r["bm25"]["top1_equal"] for r in report["datasets"].values())
    tot["bm25"]["top1_compared"] = sum(r["bm25"]["top1_compared"] for r in report["datasets"].values())
    report["totals"] = tot
    report["passed"] = all(t["prompts_equal"] == t["prompts_compared"] and t["system_equal"] == t["questions_sent"] for t in tot.values()) \
        and tot["bm25"]["top1_equal"] == tot["bm25"]["top1_compared"]
    # Negative controls: each must make the comparison fail, or the equalities above say nothing.
    controls = []
    # Control 1 restores the released wall-clock time stamp.
    upstream_agent.time = __import__("time")
    r = run_dataset("banking77")
    controls.append({"name": "wall-clock memorize time stamp (released behaviour), BANKING77",
                     "prompts_equal": {a: [r[a]["prompts_equal"], r[a]["prompts_compared"]] for a in AGENTS},
                     "rejected": all(r[a]["prompts_equal"] < r[a]["prompts_compared"] for a in AGENTS)})
    upstream_agent.time = types.SimpleNamespace(strftime=lambda *a: FIXED_TIMESTAMP, time=__import__("time").time)
    r = run_dataset("clinc150", tamper="one_char")
    controls.append({"name": "one character changed in the last compared prompt, CLINC150",
                     "prompts_equal": {a: [r[a]["prompts_equal"], r[a]["prompts_compared"]] for a in AGENTS},
                     "rejected": all(r[a]["prompts_equal"] == r[a]["prompts_compared"] - 1 for a in AGENTS)})
    orig_k1 = BM25Retriever.get_relevant_documents

    def shifted(self, query, *a, **k):  # planted: report the second-best chunk as the top one
        self.k = 2
        docs = orig(self, query, *a, **k)
        picked.append([d.metadata["chunk"] for d in docs[1:]])
        return docs[:1]
    BM25Retriever.get_relevant_documents = shifted
    r = run_dataset("nlu")
    BM25Retriever.get_relevant_documents = orig_k1
    controls.append({"name": "BM25 top-1 replaced by the second-ranked chunk, NLU",
                     "top1_equal": [r["bm25"]["top1_equal"], r["bm25"]["top1_compared"]],
                     "rejected": r["bm25"]["top1_equal"] < r["bm25"]["top1_compared"]})
    report["negative_controls"] = controls
    report["passed"] = report["passed"] and all(c["rejected"] for c in controls)
    report["langchain_note"] = ("upstream calls BM25Retriever.get_relevant_documents, which langchain-core 1.x removed "
                                "(langchain-core 1.9.5 has no such attribute); the check uses the 0.3 line where it exists")
    with open(OUT, "x") as f:
        json.dump(report, f, indent=1)
    print(json.dumps({"passed": report["passed"], "totals": tot}, indent=1))


if __name__ == "__main__":
    main()
