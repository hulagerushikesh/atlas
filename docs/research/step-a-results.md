# Step A: Gemini on 40 frozen test questions (2026-12-30)

## Repeat with the live settings (the run that counts)

`run_eval.py --research`, `RETRIEVAL_KEYWORD_STORE=qdrant`, same 40 ids, fixes off.
Raw outputs: `eval_data/reports/r2-stepA-live_20261230-144304.json`; rows in
`eval_data/research/r2/tables/per_question.csv` (condition `final`). **Cost ₹13.49.**
Descriptive only: no test runs on one batch.

Labels by the key-fact judge (`answer_correct`, essential facts under rule A1):

| | Count |
|---|---|
| Correct | 33 |
| Incomplete (a key fact missing, none contradicted) | 1 (dt-034) |
| A key fact contradicted (memory-driven wrong needs the closed-book run) | 1 (dt-061) |
| Answerable but routed out of scope | 1 (dt-019) |
| Unanswerable: out of scope or refused | 4 |

What this means for the plan:

- **Gemini is wrong on about 3 of 36 answerable questions (8%)**. The plan's power note
  expected about 10%, so H5 and H6 on Gemini alone will have few errors; the
  pooled analysis with the local writers carries them, as A2 already says.
- **The "11 incomplete" in the exploratory run below was the wrong measure.** It
  came from `answer_correctness`, which splits the full reference answer into many
  facts, not from the plan's key facts. On key facts, the one incomplete answer
  (dt-034) scores 1.0 on both faithfulness and coverage: the pattern is there but
  rare for Gemini.

## Step B, last batch, and all 120 (2026-12-30)

`drift_test_stepB2.ids` (id number mod 3 == 0, registered and pushed before the run),
same command and settings. Raw outputs: `eval_data/reports/r2-stepB2_20261230-151919.json`.
**Cost ₹13.44.** Gemini with fixes off now has one live-settings answer for every
frozen test question.

| | Batch B2 | All 120 |
|---|---|---|
| Correct | 30 | 97 |
| Incomplete | 3 | 6 |
| Key fact contradicted (closed-book run decides "memory-driven") | 2 | 3 |
| Answerable but refused or routed out | 1 | 2 |
| Unanswerable, handled | 4 | 12 |

- **Wrong on 11 of 108 answerable questions (10%)**, the rate the power note assumed.
- **Faithfulness scored all 9 wrong-but-answered rows 1.0** (6 incomplete, 3
  contradicted): on this test set it never flagged a wrong answer.
- Coverage scored 3 of the 6 incomplete answers below 1.0 and all 3 contradicted
  ones 1.0.
- Descriptive only. H5 (AUROC, paired bootstrap) runs on these rows pooled with the
  local writers' answers, after steps E–F.

Gemini spend on the test set: ₹13.46 (exploratory) + ₹13.49 + ₹14.12 + ₹13.44 =
**₹54.51**.


`drift_test_stepB1.ids` (id number mod 3 == 2), same command and settings as the
repeat. Raw outputs: `eval_data/reports/r2-stepB1_20261230-150918.json`. **Cost
₹14.12** (₹0.12 over the ₹14 asked; under the ₹20 stop rule).

| | Batch B1 | A repeat + B1 (80 of 120) |
|---|---|---|
| Correct | 34 | 67 |
| Incomplete | 2 (dt-083, dt-095) | 3 |
| Key fact contradicted | 0 | 1 |
| Answerable but refused or routed out | 0 | 1 |
| Unanswerable, handled | 4 | 8 |

So far Gemini is wrong on **5 of 72 answerable questions (7%)**. Faithfulness
scored all 3 incomplete answers 1.0; coverage flagged 1 of them (dt-095, 0.0).
Descriptive only; the tests wait for all 120.


> **Exploratory, to be repeated.** A free check after the run found it used the
> local keyword index, not the live site's (`RETRIEVAL_KEYWORD_STORE=memory`, live
> is `qdrant`). The two return the same top-20 passages in order for **0 of the 40**
> questions (mean overlap 0.66). The run also lacked the key-fact judge
> (`answer_correct`) the plan's labels use. Research runs now refuse settings that
> differ from the live site (`run_eval.py --research`) and add that judge. The same
> 40 questions are re-run that way; the numbers below are not used in the paper.

Batch `eval_data/research/drift_test_stepA.ids` (every third id), the pipeline with the
local keyword index, fixes off, `gemini-3.1-flash-lite`. Raw outputs:
`eval_data/reports/r2-stepA_20261230-134516.json`. **Cost ₹13.46** (pipeline ₹0.21 a
question, judges ₹0.12). Descriptive only: no hypothesis is tested on one batch.

| Kind | n | Refused | Faithfulness | Key facts present | Coverage (asks/gives) |
|---|---|---|---|---|---|
| Direct change | 17 | 1 | 0.94 | 0.77 | 1.00 |
| What it returns | 3 | 0 | 1.00 | 0.87 | 1.00 |
| False premise | 6 | 1 | 1.00 | 1.00 | 0.50 |
| Two pages | 10 | 0 | 1.00 | 0.89 | 1.00 |
| Unanswerable | 4 | 4 | 1.00 | 0.75 | 0.00 |
| **All** | 40 | 6 | 0.97 | 0.84 | 0.89 |

Notes for the analysis (not results):

- 11 answered questions miss at least one fact of the full reference answer
  (`answer_correctness`, not the plan's key facts), and faithfulness and coverage
  scored all 11 at 1.0. The repeat above measures key facts and finds 1. If that holds across all 120, H5 (coverage beats
  faithfulness at spotting incomplete answers) may fail. The plan reports that
  either way.
- One answerable question (dt-019) was routed out of scope. One unanswerable
  question (dt-109) got a refusal followed by extra detail, which the correctness
  judge counts as answering.

## Money re-forecast

The plan's money table assumed about ₹0.25 a question. The measured cost is
₹0.34. At that rate the remaining steps cost:

| Step | As planned | Measured rate | Cheaper option, needs a dated addendum first |
|---|---|---|---|
| A repeated with live settings | 0 | 13.49 (done) | — |
| B: other 80 questions | 15 | ≈27 | — (two batches of 40, ≈₹13.5 each) |
| C: both fixes, 120 questions | 15 | ≈40 | reuse steps A–B passages, rerun only the answer and its checks: ≈28 |
| D: fix 2 alone, 120 questions | 15 | ≈40 | drop it (an ablation, not needed for H6): 0 |
| E–F: check 360 local answers + closed-book | 30 | ≈52 | skip the answer-relevance judge: ≈39 |
| Release check before deploy | 15 | 15 | — |
| **Total still to spend (after the repeat)** | — | ≈174 | **≈109** |

Approved so far ₹104 (₹90 in the plan plus the ₹14 repeat); spent ₹26.95; unspent
about ₹77. The cheaper path needs about ₹32 more, asked step by step.

## Closed-book answers from the three local models (30 Dec, ₹0)

Each local model answered the 97 changed questions with no passages (`r2_study.py
closed`, system prompt from r1). Files: `eval_data/research/r2/test-closed__*.jsonl`,
model digests pinned in each row. About 25 minutes on the laptop; server stopped after.

| Model | Answers | Say they lack the information | Mean seconds |
|---|---|---|---|
| qwen2.5:3b | 97 | 1 | 3.7 |
| llama3.2:latest | 97 | 33 | 3.8 |
| gemma3:4b | 97 | 0 | 7.7 |

These answers are not scored yet (steps E–F). A hand look at Gemini's three answers
that the correctness judge marked as contradicting a key fact (notes, not results):

- **dt-030** (`ORDER BY true`): Gemini said 2.0 accepts it, which is the 1.5
  behaviour. qwen2.5 and gemma3 also say yes from memory. A memory-driven-wrong
  candidate under A2.
- **dt-003** (`~` full match): Gemini named the legacy parser, not the pre-2.0
  behaviour and not the reference setting. A wrong pick between passages, not a
  memory answer.
- **dt-061** (triggers): Gemini's answer says 2.0 has `CREATE TRIGGER`, which is the
  key fact; the judge's "contradicted" looks like a judge mistake. If the owner's
  labels agree, Gemini's wrong answers are 10 of 108, not 11. Kept as judged until
  the owner labels it.

## Gemini closed-book (30 Dec, ≈₹0.99 of ₹3 approved)

Gemini (`gemini-3.1-flash-lite`, no fallback) answered the same 97 changed questions
with no passages; the script stops itself before ₹3. File:
`eval_data/research/r2/test-closed__gemini-3.1-flash-lite.jsonl`. One answer says it
lacks the information. Not scored yet. Hand notes on the questions above:

- **dt-030**: from memory Gemini says `ORDER BY true` is valid (the 1.5 answer), and
  with documents it gave the same old answer. Memory-driven wrong under A2, pending
  the judge and the owner's label.
- **dt-061**: from memory Gemini says DuckDB has no triggers (old); with documents it
  correctly said 2.0 has `CREATE TRIGGER`. This supports the reading that the
  correctness judge was wrong on this row.
- **dt-003**: from memory Gemini gives `^…$` anchors, not the legacy parser it named
  with documents; the wrong answer came from a passage, not from memory.

## Local models answer the test set with Gemini's live passages (31 Dec, ₹0)

`r2_study.py local --set test`: each local writer answered all 120 frozen questions
from exactly the passages the three live runs gave Gemini (each row names its source
report in `passages_from`; all three ran on qdrant). No prompt hit the 8,192-token
window. About 2 h 20 min on the laptop; server stopped after. Not scored yet (E–F).

| Writer | Answered | Refused | Routed out (no passages) | Unanswerable, answered anyway | Answers without a citation | Mean seconds |
|---|---|---|---|---|---|---|
| Gemini (live, for reference) | 110 | 2 | 8 | 4 of 6 | — | — |
| qwen2.5:3b | 97 | 15 | 8 | 4 of 6 | 78 of 112 | 20.6 |
| llama3.2:latest | 112 | 0 | 8 | 6 of 6 | 83 of 112 | 20.2 |
| gemma3:4b | 112 | 0 | 8 | 6 of 6 | 1 of 112 | 27.7 |

"Unanswerable" counts the 6 unanswerable questions that reached the writer (the other
6 were routed out before retrieval). Notes, not results: Llama and Gemma never
refuse; Qwen refuses 13 answerable questions; Qwen and Llama mostly leave out the
[n] citations Atlas asks for, which the faithfulness judge does not need but a
reader does.

## Judges on Qwen's answers with passages (31 Dec, ≈₹13.59 of ₹15 approved)

`scripts/r2_judge.py` replays Qwen's saved answers (no new generation) through the
same judges and key facts as `run_eval.py --research`, in the three registered
batches of 40, with a stop before each batch if the forecast could pass the
approval. Reports: `eval_data/reports/r2-judge-qwen2.5_3b-step{A,B1,B2}_20261231-*.json`
(₹4.70 + ₹4.11 + ₹4.78). The tables now carry Qwen's scores in place of its unscored rows.

| On the 108 answerable questions | Gemini (live) | qwen2.5:3b, same passages |
|---|---|---|
| Correct | 97 | 68 |
| Incomplete | 6 | 9 |
| Contradicts a key fact | 3 | 16 |
| Refused | 0 | 13 |
| Routed out before retrieval | 2 | 2 |
| Wrong answers scored 1.0 on faithfulness | 9 of 9 | 3 of 25 |

Descriptive and exploratory, not the registered tests (H5 and H4 need all writers
and the owner's labels). Read with care:

- For Qwen, faithfulness **does** separate wrong from correct answers (AUROC 0.78 on
  25 wrong vs 68 correct; coverage 0.68). For Gemini it never flagged a wrong answer.
  So "faithful but incomplete" may describe a strong writer, not every writer; the
  paper must say so if Llama and Gemma look like Qwen.
- Faithfulness also marks 29 of Qwen's 68 correct answers below 1.0, so it would hold
  back many good answers too.
- 16 contradicted answers still need the closed-book comparison and labels before any
  is called memory-driven.

## Judges on Llama's answers, 80 of 120 (31 Dec, ≈₹11.31 of ₹15 approved)

Batches stepA and stepB1 cost ₹5.80 + ₹5.51 (Llama's answers are longer than
Qwen's). The budget stop refused stepB2 (₹11.31 + forecast ₹4.80 with margin could
pass ₹15), so the last 40 wait for a new approval (≈₹6).

Same 72 answerable questions (stepA + stepB1) for all three writers:

| | Gemini | qwen2.5:3b | llama3.2 |
|---|---|---|---|
| Correct | 67 | 47 | 53 |
| Incomplete | 3 | 4 | 8 |
| Contradicts a key fact | 1 | 9 | 10 |
| Refused | 0 | 11 | 0 |
| Wrong answers scored 1.0 on faithfulness | 4 of 4 | 0 of 13 | 3 of 18 |
| Correct answers scored below 1.0 | 3 of 67 | 19 of 47 | 21 of 53 |
| AUROC, faithfulness / coverage | 0.48 / 0.73 | 0.81 / 0.68 | 0.73 / 0.65 |

Exploratory. Llama looks like Qwen: for the small writers faithfulness catches most
wrong answers but also flags many right ones; for Gemini it catches none, and
coverage is the better signal.

### Llama's last 40 (31 Dec, ≈₹5.53 of ₹6 approved)

All 108 answerable questions, three writers judged:

| | Gemini | qwen2.5:3b | llama3.2 |
|---|---|---|---|
| Correct | 97 | 68 | 76 |
| Incomplete | 6 | 9 | 14 |
| Contradicts a key fact | 3 | 16 | 16 |
| Refused | 0 | 13 | 0 |
| Routed out | 2 | 2 | 2 |
| Wrong answers scored 1.0 on faithfulness | 9 of 9 | 3 of 25 | 5 of 30 |
| Correct answers scored below 1.0 | 4 of 97 | 29 of 68 | 31 of 76 |
| AUROC, faithfulness / coverage | 0.48 / 0.69 | 0.78 / 0.68 | 0.76 / 0.66 |

The 80-question pattern holds on all 108.

## Step C: both fixes on, same passages (31 Dec, ≈₹23.91 of ₹40 approved)

Registered before any answer (A2 addendum, 2026-12-31). Gemini rewrote all 120
answers from the passages the live fixes-off runs gave it, with fixes 1 and 2 on
(₹8.23), and the same judges scored them in three batches (₹5.19 + ₹5.37 +
₹5.12). Pairs are by question; the generator samples at temperature 0.1.

| 120 paired questions | Fixes off (live) | Fixes on |
|---|---|---|
| Correct | 97 | 96 |
| Incomplete | 6 | 8 |
| Contradicted a key fact | 3 | 2 |
| Answers with an unsupported claim | 4 | 1 |
| Unanswerable questions answered anyway (of 12; 6 routed out both times) | 4 | 6 |
| Refusals | 2 | 0 |

**H6 is not confirmed.** Incomplete answers did not fall: 1 got better (dt-087),
3 got worse (dt-006, dt-039, dt-096); one-sided exact McNemar p = 0.94. The
non-inferiority half holds: answers with an unsupported claim fell by 2.5 points
(upper 95% bound +0.8, under +5), from fix 2's rule against unstated details.
Fix 1 was built for the pilots' refusals; Gemini barely refuses on the test set,
so there was little for it to fix, and it led Gemini to answer 2 more of the
questions the documents cannot answer. Step D (fix 2 alone) was not run, so the
drop in unsupported claims cannot be split between the fixes. Exploratory reads
only: a few pairs may differ by sampling alone.

**Consequence for the product:** nothing to deploy. The fixes stay off, so the
₹15 release check is not needed.
