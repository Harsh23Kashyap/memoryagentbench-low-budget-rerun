"""MemoryAgentBench Test-Time Learning pipeline for a local backbone.

Reimplements the long-context agent and the BM25 agent from
https://github.com/HUST-AI-HYZ/MemoryAgentBench at commit
538026089d1a8a8eff05121d0db89b388f360eba (MIT, Copyright 2026 Yuanzhe Hu):
sentence chunker (utils/eval_other_utils.py chunk_text_into_sentences),
in_context_learning templates (utils/templates.py), tail truncation
(agent.py _truncate_context_if_needed), BM25 retrieval and prompt assembly
(agent.py _handle_bm25_rag) and the exact-match scorer (utils/eval_other_utils.py).
"""
import json
import os
import re
import string
import urllib.request

import numpy as np

CACHE = "../../cache"
DATA_DIR = os.path.join(CACHE, "datasets", "ai-hyz-MemoryAgentBench-7ea0669")
TTL_PARQUET = os.path.join(DATA_DIR, "Test_Time_Learning-00000-of-00001.parquet")
TTL_SHA256 = "5338753be48f925d03318eed66117286e3489025fabe050a547bd086cd7d79c0"
os.environ.setdefault("TIKTOKEN_CACHE_DIR", os.path.join(CACHE, "tiktoken"))
NLTK_DIR = os.path.join(CACHE, "nltk_data")

SOURCES = {
    "banking77": "icl_banking77_5900shot_balance",
    "clinc150": "icl_clinic150_7050shot_balance",
}

SYSTEM_MESSAGE = "You are a helpful assistant that can read the context and memorize it for future retrieval."
# The upstream template stamps wall-clock time into every chunk; a fixed stamp keeps prompts identical across runs.
FIXED_TIMESTAMP = "2026-01-01 00:00:00"
MEMORIZE = ('Dialogue between User and Assistant {time_stamp} \\n<User> The following context is the examples I have learned: '
            '\n{context}\n <Assistant> I have learned the examples and I will answer the question you ask.')
QUERY_LC = ("Use the provided mapping from the context to numerical label to assign a numerical label to the context. "
            "Only output \"label: {{label}}\" and nothing else. \n\n{question} \n\n label:")
QUERY_RAG = ("Use the provided mapping from the context to numerical label to assign a numerical label to the context. "
             "Only output \"label: {{label}}\" and nothing else. \n\nQuestion:{question} \n\n label:")

CHUNK_SIZE = 4096
BUDGETS = {
    "low": {"lc_tokens": 4096, "bm25_k": 1},
    "med": {"lc_tokens": 16384, "bm25_k": 4},
}

_ENC = None


def encoder():
    global _ENC
    if _ENC is None:
        import tiktoken
        _ENC = tiktoken.encoding_for_model("gpt-4o-mini")
    return _ENC


def n_tokens(text):
    return len(encoder().encode(text, disallowed_special=()))


def load_ttl(dataset):
    import pandas as pd
    df = pd.read_parquet(TTL_PARQUET)
    source = SOURCES[dataset]
    rows = [r for _, r in df.iterrows() if r["metadata"]["source"] == source]
    if len(rows) != 1:
        raise ValueError(f"expected one row for {source}, found {len(rows)}")
    r = rows[0]
    questions = [str(q) for q in r["questions"]]
    answers = [[str(a) for a in ans] for ans in r["answers"]]
    return r["context"], questions, answers


def chunk_text_into_sentences(text, chunk_size=CHUNK_SIZE):
    import nltk
    if NLTK_DIR not in nltk.data.path:
        nltk.data.path.insert(0, NLTK_DIR)
    enc = encoder()
    sentences = nltk.sent_tokenize(text)
    chunks, current, count = [], [], 0
    for sentence in sentences:
        k = len(enc.encode(sentence, allowed_special={"<|endoftext|>"}))
        if count + k > chunk_size:
            chunks.append(" ".join(current))
            current, count = [sentence], k
        else:
            current.append(sentence)
            count += k
    if current:
        chunks.append(" ".join(current))
    return chunks


def wrap(chunk):
    return MEMORIZE.format(context=chunk, time_stamp=FIXED_TIMESTAMP)


def lc_context(chunks, budget_tokens):
    context = ""
    for c in chunks:
        context = (context + "\n" + wrap(c)).strip()
    enc = encoder()
    ids = enc.encode(context, disallowed_special=())
    if len(ids) > budget_tokens:
        context = enc.decode(ids[-budget_tokens:])
    return context


class BM25Index:
    """langchain_community BM25Retriever behaviour: whitespace split, BM25Okapi defaults, argsort top-n."""

    def __init__(self, docs):
        from rank_bm25 import BM25Okapi
        self.docs = docs
        self.bm25 = BM25Okapi([d.split() for d in docs])

    def top(self, query, k):
        scores = self.bm25.get_scores(query.split())
        order = np.argsort(scores)[::-1][:k]
        return [int(i) for i in order], [float(scores[i]) for i in order]


def lc_prompt(context, question):
    return context + "\n" + QUERY_LC.format(question=question)


def rag_prompt(retrieved, question):
    message = QUERY_RAG.format(question=question)
    memory = "\n".join(f"Memory {i + 1}:\n{t}\n" for i, t in enumerate(retrieved))
    return memory + "\n" + message, message


def label_support(visible_text, gold_labels):
    labels = re.findall(r"label: (\d+)\b", visible_text)
    gold = set(gold_labels)
    return sum(1 for x in labels if x in gold), len(labels), len(set(labels))


def visible_examples(text):
    """(example text, label) pairs; the sentence chunker often joins 'text?' and 'label: N' with a space."""
    return [(t.strip(), lab) for t, lab in re.findall(r"(?:^|\n)([^\n]*?)\s+label: (\d+)\b", text)]


def _words(text):
    return set(re.findall(r"[a-z0-9']+", text.lower()))


def nearest_example_label(visible_text, question):
    """Label of the visible example with the highest word-set Jaccard overlap with the question (first on ties)."""
    qw = _words(question)
    best, best_score = None, -1.0
    for text, lab in visible_examples(visible_text):
        w = _words(text)
        score = len(qw & w) / max(1, len(qw | w))
        if score > best_score:
            best, best_score = lab, score
    return best


def normalize_answer(text):
    text = text.lower()
    text = "".join(ch for ch in text if ch not in string.punctuation)
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def parse_output(output_text, answer_prefix="Answer:"):
    patterns = [re.compile(f"(?:{answer_prefix})(.*)(?:\n|$)", flags=re.IGNORECASE),
                re.compile(r"(?:^)(.*)(?:\n|$)")]
    for pattern in patterns:
        match = pattern.search(output_text)
        if match:
            extracted = match[1].strip()
            return re.sub(f"^{re.escape(answer_prefix)}", "", extracted, flags=re.IGNORECASE).strip()
    return None


def strict_em(output, gold_labels):
    """The released metric for the classification sets: exact match on the parsed first line."""
    parsed = parse_output(output)
    if parsed is None:
        return False
    return any(normalize_answer(parsed) == normalize_answer(g) for g in gold_labels)


def label_parse(output):
    first = (output or "").strip().split("\n", 1)[0]
    m = re.match(r"\s*(?:label\s*:?\s*)?(\d+)\b", first, flags=re.IGNORECASE)
    return m.group(1) if m else None


def lenient_em(output, gold_labels):
    """Accepts '28' and 'label: 28' on the first line; the upstream README recommends flexible parsing."""
    return label_parse(output) in set(gold_labels)


def ollama_chat(model, prompt, seed, temperature=0.7, num_predict=20, num_ctx=32768,
                host="http://127.0.0.1:11434", timeout=1800):
    body = {
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM_MESSAGE}, {"role": "user", "content": prompt}],
        "stream": False,
        "keep_alive": "60m",
        "options": {"temperature": temperature, "seed": seed, "num_predict": num_predict, "num_ctx": num_ctx},
    }
    req = urllib.request.Request(host + "/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        out = json.loads(resp.read())
    return body, out
