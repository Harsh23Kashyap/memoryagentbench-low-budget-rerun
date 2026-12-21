# Findings: a local-backbone replication of the low-budget BM25 and long-context comparison on MemoryAgentBench Test-Time Learning, with intervals

Paper: Hu, Wang and McAuley, "Evaluating Memory in LLM Agents via Incremental Multi-Turn Interactions" (MemoryAgentBench), ICLR 2026, arXiv 2507.05257v4. Code: github.com/HUST-AI-HYZ/MemoryAgentBench at commit 538026089d1a8a8eff05121d0db89b388f360eba (MIT). Data: Hugging Face ai-hyz/MemoryAgentBench, revision 7ea066982b140a19337e17e60d45d4076e042faf. Written 2026-12-09, reordered 2026-12-14, rewritten 2026-12-15 for fix round 1 (wording, re-analysis of stored outputs), and updated the same day with the amendment 2 result, its second implementation, its clean rerun and an upstream fidelity check. Earlier wording that this round withdraws is listed under Errata.

## What kind of study this is

This is a local-backbone replication, not a reproduction of the paper's numbers. The release has no per-example outputs and every Table 18 backbone is a paid API, so no paper number could be re-scored exactly. The study reran the paper's low-budget comparison with a 7B model at 4-bit on this laptop and added intervals, repeats, new sets and a per-question analysis. Every conclusion below holds for this backbone and these five memorized contexts only.

## Result in five lines

1. Amendment 2, the within-question intervention (1,980 calls on the 99 held-out discordant questions, hash-sealed locally before any call, C37). On this backbone, changing the label of the nearest gold-label example to a wrong one lowers accuracy by **12.3 points more than the same change to a distant gold-label example, 95% interval +6.3 to +18.8** (+4.2 to +25.1 over the 3 contexts, C40). Giving the nearest example in the other agent's prompt the gold label raises accuracy by only **2.2 points more than a distant edit, -0.2 to +5.1** (C41). The sealed reading is (b), one direction only: the nearest gold-label example drives the answer when it is taken away, and adding one does not reliably help, since I's interval includes zero (C42).
2. Amendment 1 lead result, 300 new questions (NLU, TREC Coarse, TREC Fine), all at one model window: BM25 top-1 minus the long-context agent is **-2.7 points, 95% interval -7.6 to +2.3** over questions and -9.1 to +4.7 over the 3 contexts. Inconclusive (C34).
3. Comparison with Table 18, BANKING77 only (80 questions, 5 repeats): **+6.3 points, 95% interval -5.3 to +18.0**. Long context, the control, scored 64.3% and BM25 70.5%. The paper's +9.0 (one run of 100 questions, GPT-4.1-mini) lies inside this interval (C4).
4. Held-out association: on the 99 new questions where only one agent's visible context holds the gold-label nearest example, that agent scores **+12.5 points higher on average, 95% interval +4.2 to +20.6** (C24). The matched agent is ahead on 28, tied on 63 and behind on 8 of the 99 (C32). Resampling the 3 contexts widens the interval to +0.6 to +29.3 (C33). The match needs the gold label, so this is an association, not a routing rule and not a causal estimate.
5. The sealed mechanism hypothesis H2 failed its outcome (a). Outcome (a) needed the concordant gap inside a 5-point margin; the pooled concordant interval ends at +5.5 (C25). The concordant result is inconclusive, which is not the same as the two agents being equal.

Both sealed primaries are inconclusive: the 180-question gap is +7.4 (-0.6 to +15.6, C1) and the 480-question pool is +1.1 (-3.1 to +5.4, C21). On this backbone and these contexts the study cannot say which agent is better on average at this budget.

## What was tested

Table 18 of the paper (appendix "Strict Compute-Matched Comparative Experiments", GPT-4.1-mini, BANKING77, 100 questions, one run per cell) reports BM25 top-1 retrieval at 83.0 and a tail-truncated long-context agent at 74.0 at a budget of about 4K tokens. The text says "RAG (83.0) significantly outperforms LC models (74.0)". The cell reports no interval and no repeat. The paper does not say whether a test was run or whether "significantly" is meant in the statistical sense.

This study ran that low-budget comparison with qwen2.5:7b-instruct-q4_K_M through Ollama 0.32.1, model digest prefix 845dbda0ea48, temperature 0.7 as in the released configs, and 5 seeded repeats per question and arm (C13). The two agents were written for this study from the released code. Chunks are 4,096-token sentence chunks and the memorize template is the in-context-learning one. The long-context agent sees the last 4,096 tokens and the retrieval agent sees the top-1 BM25 chunk. After the seals, the released code itself was run with the model call stubbed: it builds byte-identical prompts for 480 of 480 long-context and 480 of 480 BM25 calls, and langchain_community's BM25Retriever picks the same top-1 chunk on 500 of 500 questions (C47, under Checks). The protocol was hash-sealed locally at 2026-12-09T01:05:57+0530, before any evaluation-cohort output existed (results/freeze.json, 11 files).

Sealed cohort: BANKING77 questions 20 to 99 (80) and all 100 CLINC150 questions, 180 in total. BANKING77 questions 0 to 19 were the development slice and are excluded. CLINC150 was never touched in development and is not part of Table 18.

Amendment 1 (AMENDMENT-1.md, hash-sealed at 2026-12-14T07:11:47+0530 in results/freeze-a1.json, before any amendment output) was written after the sealed primary came out inconclusive. It adds NLU, TREC Coarse and TREC Fine, questions 0 to 99 of each: 300 questions never opened in development. It keeps the same code, call seeds, templates and lenient parse and changes one thing, a model window of 8,192 tokens on a shared Ollama server. The sealed 180 ran at a window of 32,768. The 120 development calls repeated at 8,192 gave 120 of 120 identical outputs (C29), and under the sealed rule this made the 480-question pool the amended primary. Because that pool mixes two windows and five sets, this round reports its verdict as recorded and treats it as a descriptive cohort average. The 300 new questions, all at one window, are the lead amendment result.

TREC Coarse and TREC Fine use the same 100 question texts (100 of 100 question sha256 values match) with different contexts and label sets (C39). In every pooled result below, those two sets are not independent question samples.

Amendment 2 (AMENDMENT-2.md, hash-sealed at 2026-12-15T00:11:34+0530 in results/freeze-a2.json, before any call) is described under Amendment 2.

## Amendment 2: within-question intervention

The held-out association compares two contexts that differ in thousands of tokens. Amendment 2 asks whether the nearest example itself changes the answer. On each of the 99 held-out discordant questions it makes four edits, each changing only the label digits of one visible example in place:

- near_remove: in the arm that holds the match, the nearest example's gold label becomes a wrong label.
- far_remove (control): in the same arm, the most distant other gold-label example gets the same change.
- near_insert: in the other arm, the nearest example's label becomes the gold label.
- far_insert (control): in that arm, the most distant wrong-label example of the same digit count gets the gold label.

Near and far edits of one kind change the prompt by the same characters, and no edit changes the o200k token count. The removal effect R is far_remove accuracy minus near_remove accuracy, and the insertion effect I is near_insert minus far_insert, each the mean over the 99 questions. The reading was fixed before any output: (a) both intervals above zero, the nearest example drives the answer for this backbone in both directions; (b) exactly one above zero, a one-directional effect; (c) both inside plus or minus 5 points, the amendment 1 association is not causal for this backbone; (d) anything else, inconclusive. The sealed power note says a null is more likely to read (d) than (c).

Run: the screen passed (24 of 24 calls, 0 errors, 24 parsed, largest prompt 4,521 server tokens; its accuracies were not read). The main run made 1,980 of 1,980 calls between 00:15 and 02:38 on 2026-12-15 with 0 call errors; 97.8% of outputs parsed (sealed floor 90%) and the largest prompt was 4,531 server tokens, under the 8,192 window (results/extension-run-a2.json).

Result, 99 held-out discordant questions, 5 repeats per edit, accuracy as the mean of each question's 5 repeats (results/analysis-a2-main.json):

| Contrast | Point | 95% interval over questions | Over the 3 contexts |
|---|---|---|---|
| **R, removal: distant edit minus nearest edit, on the agent holding the match (primary)** | **+12.3** | **+6.3 to +18.8** | +4.2 to +25.1 |
| **I, insertion: nearest edit minus distant edit, on the other agent (primary)** | **+2.2** | **-0.2 to +5.1** | -0.6 to +6.8 |
| Removal total: unedited minus nearest edit | +16.6 | +9.9 to +23.4 | +7.3 to +32.5 |
| Insertion total: nearest edit minus unedited | +3.8 | +1.8 to +6.1 | +1.6 to +6.4 |
| Distant removal minus unedited | -4.2 | -7.3 to -1.6 | -9.2 to -0.9 |
| Distant insertion minus unedited | +1.6 | -0.4 to +3.8 | -2.3 to +4.4 |
| Planted wrong label in the output, nearest minus distant removal | +9.5 | +4.4 to +15.2 | +1.8 to +23.1 |
| Old wrong label kept in the output, nearest minus distant insertion | +0.8 | -3.6 to +5.3 | -5.5 to +5.7 |

Accuracy levels: on the agent holding the match, 54.9% unedited, 50.7% after the distant edit and 38.4% after the nearest edit; on the other agent, 42.4% unedited, 44.0% after the distant edit and 46.3% after the nearest edit. After the nearest removal edit 16.0% of outputs are exactly the planted wrong label, against 6.5% after the distant one (C43).

Reading, as fixed before any output: R's interval is above zero and I's is not, so the result is (b), one direction only (C42). It is not (c), because I's upper bound (+5.1) passes the 5-point margin; a small insertion effect is not ruled out. For this backbone, the association of amendment 1 is partly causal: removing the gold label from the nearest example costs accuracy beyond what a same-size distant edit costs, and the model copies the planted label. Placing the gold label on the nearest example of a context that lacks a match does not bring accuracy up to the matched level (46.3% against 54.9% unedited on the other side).

By subgroup, each with its own interval and none sealed as a separate test (C44): removal effect NLU +25.0 (+10.8 to +40.8, 24 questions), TREC Coarse +10.3 (+1.7 to +20.6, 35), TREC Fine +6.5 (-2.5 to +16.0, 40); BM25 holding the match +14.6 (+7.0 to +22.9, 63), long context holding it +8.3 (-1.7 to +19.4, 36). Insertion effect, BM25 chunk edited +0.6 (-2.8 to +3.9, 36), long-context window edited +3.2 (0.0 to +7.0, 63).

Checks on this run: a second implementation (validate/validate_a2.py, no package code imported) rebuilt every edit by diffing each edited prompt against its unedited amendment 1 prompt and passed 28 of 28 checks with 17 of 17 planted corruptions rejected (C45). A clean rerun of all 1,980 calls (fresh environment from the same lock file under /tmp, deleted after; env -i with no credentials; the same shared server, not restarted) gave 1,980 of 1,980 identical outputs, 0.0-point differences in every condition and the same reading (b), and its second implementation also passed with 17 of 17 corruptions rejected (results/rerun-a2.json, results/a2-rerun-validation.json, C46). Every call has a fixed seed, so this shows that the pipeline replays; it does not measure sampling noise.

While writing the second implementation, two points of definition came up. They were written down before any accuracy of the main run was read:

- PROTOCOL.md says "word-set Jaccard" without naming the tokens. Of five readings tried, only lowercase [a-z0-9']+ runs reproduce the recorded Jaccard values (396 of 396 edited prompts). With \w+ tokens the edited example is still a nearest one on 97 of 99 questions (near_remove) and 94 of 99 (near_insert).
- The sealed nearest rule skips an example split by a memorized-chunk wrapper. Rejoined, one such example would be the nearest for 1 question-arm pair (NLU question 42, long-context arm), and it carries the gold label, so under that reading NLU question 42 would not be discordant (1 of 99).

## Amendment 1: the 300 new questions and the five sets

| Set, 5 repeats per question and agent | Questions | Long context (control) | BM25 | Gap, BM25 minus long context, 95% interval |
|---|---|---|---|---|
| New sets only, A1-new (lead amendment result, one window) | 300 | 51.2% | 48.5% | **-2.7 (-7.6 to +2.3)**; over 3 contexts -9.1 to +4.7 |
| NLU | 100 | 57.8% | 61.0% | +3.2 (-7.2 to +13.4) |
| TREC Coarse | 100 | 70.4% | 63.2% | -7.2 (-14.8 to +0.2) |
| TREC Fine | 100 | 25.4% | 21.2% | -4.2 (-11.6 to +3.2) |
| BANKING77 (sealed cohort, window 32,768) | 80 | 64.3% | 70.5% | **+6.3 (-5.3 to +18.0)** |
| CLINC150 (sealed cohort, window 32,768) | 100 | 57.2% | 65.6% | +8.4 (-2.2 to +19.4) |
| Pooled, A1-pooled (sealed amended primary; descriptive here) | 480 | 54.6% | 55.7% | +1.1 (-3.1 to +5.4); over 5 contexts -5.4 to +8.3 |
| Paper, Table 18, GPT-4.1-mini, BANKING77 | 100, one run | 74.0 | 83.0 | +9.0, no interval |

Each question-level interval is a percentile bootstrap over questions within set strata, 10,000 resamples. The context-level intervals resample contexts and then questions; with 3 or 5 contexts they are coarse and only bound the spread. Each per-set interval crosses zero. Pooled accuracies weight each question equally (C30).

The per-set gaps run from -7.2 to +8.4, Cochran's Q is 8.32 on 4 degrees of freedom (p 0.081) and I squared is 0.52 (C35), so the pool averages sets that may differ: the two sealed sets lean towards BM25 and the two TREC sets towards long context. The pool is not compared with Table 18. The one like-for-like comparison is BANKING77, where this study's +6.3 has the paper's +9.0 inside its interval. The sign changes on the TREC sets are a difference in setup (other datasets, another backbone, 5 repeats). They do not contradict the reported cell.

## The nearest-example match

Before any model call, each question was tagged once per agent by one rule: find the example in that agent's visible context most similar to the question (word-set Jaccard, first on ties) and check whether it carries the gold label. Call this a match (results/prepared). In concordant questions both agents have the same match status, and in discordant questions only one has it. On a discordant question the aligned gap is the accuracy of the agent with the match minus the accuracy of the other. The tag uses the gold label, which no deployed system has.

## Held-out association (amendment 1)

| Discordant questions | Questions | Aligned gap, 95% interval |
|---|---|---|
| New sets only (NLU, TREC Coarse, TREC Fine), never used in development | 99 of 300 | **+12.5 (+4.2 to +20.6)**; over 3 contexts +0.6 to +29.3 |
| All five sets | 168 of 480 | +15.2 (+8.3 to +22.0) |
| Sealed run (BANKING77, CLINC150) | 69 of 180 | +19.1 (+7.2 to +30.7) |

The three rows share questions (the 168 contain the 99 and the 69), so they are not three independent tests.

Split of the 99 by which agent holds the match (post-seal re-analysis, results/reanalysis-r1.json, C31 and C32):

| Held-out discordant subgroup | Questions | Long context | BM25 | BM25 minus long context, 95% interval | Matched agent higher, same, lower |
|---|---|---|---|---|---|
| Only the BM25 chunk holds the match | 63 | 43.5% | 53.0% | +9.5 (+0.6 to +18.4) | 16, 42, 5 |
| Only the long-context window holds it | 36 | 58.3% | 40.6% | -17.8 (-33.9 to -2.2) | 12, 21, 3 |
| All 99 | 99 | | | aligned +12.5 (+4.2 to +20.6) | 28, 63, 8 |

The BM25-only gap minus the long-context-only gap is +27.3 points (+9.2 to +45.3). On held-out sets the association runs both ways: each agent does better where its own context holds the match. On 63 of the 99 questions the two agents have the same 5-repeat accuracy, so the +12.5 is a mean difference carried by about a third of the questions, not a per-question winner rate.

Concordant questions, BM25 minus long context: +0.4 (-4.9 to +5.5) on 312 of 480, and -3.9 (-9.7 to +2.2) on the 201 new ones (C25). The sealed sets alone gave +8.1 (-2.2 to +18.6) on 111. These differ by set, and none is conclusive.

## How much a per-question choice could gain

On the 480 questions the better fixed agent is BM25 at 55.7%. Picking the better agent per question after seeing its 5 outcomes would add 13.0 points (+10.4 to +15.9). Picking on repeats 0 to 2 and scoring on repeats 3 and 4 adds 12.2 points (+9.5 to +15.0). Routing by the gold-label match adds 2.3 (+0.75 to +3.9) (C36). All three use the answers. They bound what a router could gain on this backbone; none is a usable rule, and no label-free router was built.

## Sealed primary (180 questions)

Pooled paired gap, BM25 top-1 accuracy minus long-context accuracy, as the mean over 180 questions of each question's 5-repeat accuracy: **+7.4 points, 95% interval -0.6 to +15.6** (percentile bootstrap over questions within dataset strata, 10,000 resamples; -0.7 to +15.6 over the 2 contexts). Label: actual local execution, separately implemented local validation, clean rerun.

The sealed decision rule calls this inconclusive: the interval includes zero and extends past the 5-point equivalence margin. The target stated before the run, an interval above zero, was missed. The direction agrees with Table 18, but this design cannot confirm a significant difference. Pooled over the 180 questions, long context scored 60.3% and BM25 67.8% (correct calls, long context and BM25: BANKING77 257 and 282 of 400, CLINC150 286 and 328 of 500).

The control is the long-context agent at the same budget, with the same backbone, prompts, sampling and memorized stream. Its mean prompt length is within 3% of the BM25 arm: 4,143 against 4,182 tokens on BANKING77 and 4,139 against 4,036 on CLINC150.

## The sealed mechanism result and a descriptive breakdown (180 questions)

- Discordant questions, 69 of 180: the agent with the match scores +19.1 points higher on average, 95% interval +7.2 to +30.7. BANKING77: +28.8 (+15.3 to +43.5), 34 questions. CLINC150: +9.7 (-8.6 to +28.0), 35 questions.
- Concordant questions, 111 of 180: BM25 minus long context is +8.1 points (-2.2 to +18.6). Outcome (a) needed this inside the 5-point margin, so neither (a) nor (b) is met, and the sealed run reads as outcome (c), no reliable winner on this backbone and these two contexts.

A post-seal breakdown of the same 180 questions, with no intervals (results/diagnostic-mechanism.json). Each row is descriptive:

| Match (most similar visible example has the gold label) | Questions | Long context | BM25 | Gap |
|---|---|---|---|---|
| Only in the BM25 chunk | 38 | 49.0% | 72.1% | +23.2 |
| Only in the long-context tail | 31 | 89.7% | 75.5% | -14.2 |
| In both | 29 | 77.9% | 86.2% | +8.3 |
| In neither | 82 | 48.3% | 56.3% | +8.1 |

The CLINC150 edge (+8.4) appears although the two agents hold the match at almost the same rate there (35% against 34% of questions). On a per-question count, 48 of 180 questions favour BM25, 31 favour long context and 101 tie on 5-repeat accuracy. The two contexts hold about the same mean number of gold-label examples (BANKING77 cohort 2.85 for BM25 against 3.01 for long context, CLINC150 1.83 against 1.90). Equal means do not show that the counts are equal question by question.

## What failed

- No headline number of the paper was reproduced. Exact re-scoring was impossible (no released outputs, paid backbones), so the study is a local-backbone replication.
- The long-context level on the development slice missed its tolerance. The band stated before the run was 25 points from each paper number; long context scored 45.0% against 74.0, 29.0 points away. This criterion failed. BM25 at 71.7% against 83.0 is inside the band (C38). The same arm on the BANKING77 cohort later scored 64.3%.
- The sealed mechanism hypothesis H2 failed its outcome (a) in the sealed run (concordant +8.1, -2.2 to +18.6) and in amendment 1 (+0.4, -4.9 to +5.5, past the margin by 0.5 points). The discordant result must not be read as confirming H2.
- The target fixed before the run, an interval above zero, was missed in the sealed run and again in the amendment. The sealed design had about 50% power for a true 9-point gap; PROTOCOL.md stated this before the run.
- The sealed prediction that the BANKING77 gap exceeds the CLINC150 gap did not hold: +6.3 against +8.4.
- The released strict exact-match metric scores 0 of 1,800 sealed outputs. The backbone writes every answer as "label: N" and the released parser expects the bare number. The primary metric is the lenient parse fixed before the seal. Under the upstream substring match the same outputs score 66.25% and 73.75% on BANKING77 and 59.0% and 65.6% on CLINC150 (long context and BM25), the same ordering.
- The parse rule is ambiguous for one question. TREC Coarse question 31, long context, has 5 outputs that read "4 label: 4" (gold 4). The sealed prefix parser scores them correct; a strict reading of the PROTOCOL.md text scores them wrong. The conservative reading gives a held-out aligned gap of +11.5 (+3.0 to +20.0) and a pooled gap of +1.29 (-3.04 to +5.58), shown as +1.3 (-3.0 to +5.6) in C26, against +1.08 under the sealed prefix rule; the verdicts are the same. The 180 of 180 checks under the restated rule validate the implemented rule only (C27).
- The first validation of amendment 1 did not pass for main or rerun (results/main-a1-validation.json, results/rerun-a1-validation.json), because it used the strict reading above; 5 of 4,800 outputs score differently. Both records are kept, and results/validation-disposition.json names the passing sealed-parse records.
- Amendment 2 did not show an insertion effect: I is +2.2 (-0.2 to +5.1), so outcome (a), the nearest example driving the answer in both directions, was not met (C41, C42).
- The first validation of amendment 2 did not pass (results/a2-main-validation.json). One check compared the bare letter "b" with the analysis verdict text "(b) one direction only ..." and could never match; every other check passed. In that record all 17 corruptions count as rejected only because the broken check always failed, so its corruption list says nothing. The validator was fixed and rerun into results/a2-main-r2-validation.json, which passes (C45); results/validation-disposition.json names it, and the first record stays as written.
- The first clean rerun session of the sealed run ran out of time with 3 of 4 arms done (results/rerun-progress-3of4.json). The fourth arm ran in a later session.

## Checks

- Second implementation of the sealed run (validate/validate_ttl.py, no package code imported): 77 of 77 checks passed on the main run, 13 of 13 planted corruptions were rejected, 0 of 1,800 rescorings disagreed, and all 44 reported numbers were recomputed. Its own bootstrap gives the primary interval as -0.7 to +15.6, and a second resampling stream gives -0.6 to +15.3, within the 1-point tolerance of the sealed -0.6 to +15.6.
- Second implementation of amendment 1 with the sealed parse rule restated: 180 of 180 checks and 15 of 15 planted corruptions rejected, for main and rerun. In the strict-parse records the corruption count tells nothing, because the clean state already fails.
- Sealed run: 1,800 calls, 1,800 receipts, 0 call errors, parse rate 1,800 of 1,800. Amendment 1: 3,000 main calls and 3,000 rerun calls, 0 call errors.
- Call seeds: seed = 1000 x (repeat + 1) + question index. Seeds are unique within each run directory. The same seed recurs across the two arms of a set by design (paired calls) and across sets for equal question indices.
- Prompt length at the 8,192 window: the largest prompt the server counted in any amendment 1 run was 4,531 tokens (results/reanalysis-r1.json scope), so no prompt was cut and the match tags were intact. The earlier o200k count of 4,202 tokens did not show this on its own.
- Clean rerun of the sealed run: a fresh virtual environment from the same lock file, an empty tokenizer cache, env -i with no credentials and a newly started Ollama server. 1,800 of 1,800 outputs, prompts and correctness flags were identical, and the verdict was inconclusive in both (results/rerun.json, results/rerun-validation.json, 76 of 76 checks; main has 77 because only the main run has extension-run.json).
- Clean rerun of amendment 1 (fresh environment from the same lock, env -i): 2,999 of 3,000 outputs and 3,000 of 3,000 correctness flags identical, same pooled gap and verdict (C28). The one differing output did not change its score.
- Amendment 2: second implementation 28 of 28 checks and 17 of 17 planted corruptions rejected on the main run and on the clean rerun; the clean rerun gave 1,980 of 1,980 identical outputs (C45, C46). The edited prompts were sent only after each was checked against its sealed sha256.
- Every call has a fixed seed. Identical outputs show that the pipeline replays; they do not measure sampling noise. The noise measure is the spread across the 5 repeats: correctness changed on 11.3% (long context) and 10.0% (BM25) of BANKING77 questions and on 8.0% and 12.0% of CLINC150 questions. These shares are descriptive and carry no interval.
- Upstream fidelity (scripts/upstream_fidelity.py, run after the seals in a scratch environment outside environment/ with langchain-community 0.3.31, langchain-core 0.3.86, rank-bm25 0.2.2 and tiktoken 0.9.0; results/upstream-fidelity.json). It runs the released ConversationCreator, memorize loop and AgentWrapper.send_message for the long-context agent and the BM25 agent on all 100 questions of the five sets, replacing only the OpenAI client (a stub records the messages), the Hugging Face download (the local copy, sha256 checked), the wall-clock memorize time stamp (fixed, as in this study) and the unused torch and transformers imports. The upstream user messages equal this study's prompts byte for byte on 480 of 480 long-context and 480 of 480 BM25 calls that the study ran, the system message matches on 1,000 of 1,000 calls, and BM25Retriever picks the same top-1 chunk as this study's BM25 code on 500 of 500 questions. Three planted differences were each detected: the released wall-clock time stamp (0 of 80 prompts equal on BANKING77 in each arm), one changed character (99 of 100 on CLINC150) and the second-ranked chunk reported as the top one (0 of 100 on NLU) (C47). The current langchain-core 1.x no longer has the get_relevant_documents method the released code calls, so the check uses the 0.3 line.
- validate/check_claims.py re-reads every claim number in claims.json and CLAIMS.md from its JSON pointer: 48 of 48 claims resolve, and 144 sealed-run, pooled, re-analysis and amendment 2 numbers plus 55 amendment 1 numbers are recomputed; C45 and C47 are checked against their records. With --corruptions it plants 13 wrong values that are not rounding variants (for example 66.3 for 64.3 in C4, 14.5 for 12.5 in C24, 14.3 for 12.3 in C40, 1,978 for 1,980 in C46) and one broken pointer; 14 of 14 were rejected. The earlier planted test (64.2 for 64.3 in C4) only tested rounding, since 257 of 400 is 64.25%.

## Errata

These sentences were sealed or published earlier. Each record stays as written; this list states what replaces it.

- BASELINE_FIDELITY.md, Tolerance: "at least 40% (well above the 0.6 zero-shot floor)". The 0.6 is a Table 16 MCC, not an accuracy, so the sentence compares two metrics. The 40% threshold has no matched zero-shot accuracy behind it; for scale, uniform guessing over 77 labels gives 1.3%.
- BASELINE_FIDELITY.md, Verdict: "report the long-context level as a backbone-scale discrepancy, not a fidelity failure". By the band stated before the run it was a failed criterion (C38).
- Earlier FINDINGS.md and C21: "The paper's +9.0 lies above this interval" for the 480 pool. Withdrawn: the pool covers five sets and Table 18 covers BANKING77 only.
- Earlier FINDINGS.md: "The study finds no reliable winner between the two agents at this budget". Replaced by the scoped sentence above (this backbone, these contexts, inconclusive).
- Earlier FINDINGS.md: "a property ... that predicts which agent wins a discordant question" and "the match predicts the winner". No prediction rate was measured and the tag needs the gold label; the result is an association with a mean gap.
- Earlier FINDINGS.md and C24: "that agent wins by +12.5 points". It is a mean accuracy difference; the matched agent is ahead on 28 of 99 questions.
- Earlier C5: "that agent wins by 19.1 points". It is a mean accuracy difference over the 69 sealed-run discordant questions; C5 now says "scores 19.1 points higher on average".
- Earlier C20: "the agent with the match wins its discordant questions by 28.8 points on BANKING77". Also a mean accuracy difference; C20 now says "scores 28.8 points higher on average".
- Earlier FINDINGS.md, C37 and the site: amendment 2 "has no result yet" and "Running now". The run finished at 02:38 on 2026-12-15; its result is under Amendment 2.
- Earlier FINDINGS.md: "Where both agents share the match status, this study shows no gap that holds up". The interval reaches +5.5, past the margin, so the result is inconclusive, not equivalence.
- Earlier C7: "over 480 questions in amendment 1 this concordant lead does not hold". The sealed sets give +8.1 and the new sets -3.9, which shows that sets differ, not that the lead was refuted.
- Earlier FINDINGS.md: "Both agents reimplement the released code". At the time the upstream pipeline had not been run and the retriever's library source had not been read. Both have now been checked (C47): the agents were written from the released code and build the same prompts.
- Earlier FINDINGS.md: "Gold-label counts do not separate the arms". Only means were compared.
- Earlier FINDINGS.md: "call seeds unique". Unique within each run directory only (see Checks).
- Earlier FINDINGS.md: "A planted wrong value (64.2 for 64.3 in C4) was rejected". That tested rounding; the new test is under Checks.
- GAP.md: "A 9-point gap ... so 'significantly outperforms' is not tested in the paper". The paper reports no interval or repeat for the cell; whether a test was run is not stated.
- Earlier title: "the low-budget BM25 win". The amended estimates are inconclusive, so the title no longer says "win".

## Limits

- One backbone, a 7B model at 4-bit quantization, in place of GPT-4.1-mini. The gap and the association may differ on a stronger model.
- One budget, the low one.
- Questions share one memorized context per set, five in all (three for the held-out 99). The question-level intervals are conditional on these contexts; the context-level intervals are shown beside them and are coarse with 3 to 5 units.
- TREC Coarse and TREC Fine share all 100 question texts, so pooled results over both count those questions twice with different contexts.
- The nearest-example tag is a word-set Jaccard rule chosen before the seal, with the tokenizer unstated in PROTOCOL.md (see Amendment 2). A different similarity could tag different questions.
- The 480 pool mixes a window of 32,768 (180 questions) and 8,192 (300 questions); the window check covered 120 BANKING77 development calls only.
- Memorize time stamps are fixed instead of wall-clock time, and one visible example per long-context prompt is cut from its label by a chunk boundary.
- Amendment 2 edits label digits only, one example per prompt, on the nearest example as defined by the sealed Jaccard rule. A different similarity, an edit to the example text, or more than one example could give a different effect. The planted wrong label is the other agent's nearest label on 71 of 99 questions and the most frequent wrong label of the right length on 28.
- The amendment 2 unedited condition reuses the amendment 1 main outputs (same prompts, seeds and settings) instead of a fresh call; only the edited prompts were called.
- The re-analysis in results/reanalysis-r1.json (subgroup splits, win, tie and loss counts, context-level intervals, heterogeneity, router headroom) was done after the seals and is not a sealed test.
- Context size by o200k count is 106,278 tokens on BANKING77 against 103K in the paper, which does not state its counting rule.

## Unrun

- Medium budget, both arms. With `PKG` set to this package directory, run from the toolkit directory: `python3 -m prt heavy -- "$PKG/environment/.venv/bin/python" "$PKG/scripts/run_arm.py" --dataset banking77 --arm bm25 --budget med --qi 20-99 --repeats 5 --out main-banking77-bm25-med`, and the same with `--arm lc --out main-banking77-lc-med`. One medium BM25 call took 112.6 s of prefill, so it did not fit the budget.
- High budget (full context): needs a model window above 106K tokens.
- Other backbones and GPT-4.1-mini.
- A label-free rule that routes each question to BM25 or long context. The headroom figures above bound it; no such rule was built or tested.
- A cohort with many independent contexts.
