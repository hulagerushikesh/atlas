# Step A: Gemini on 40 frozen test questions (2026-12-30)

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

- 11 answered questions miss a key fact (one contradicts one), and the faithfulness
  check scores **every one of them 1.0**. This is the paper's central pattern
  ("faithful but incomplete"), now on held-out questions.
- The coverage check also scored all 11 at 1.0: it saw no gap either. If that holds across all 120, H5 (coverage beats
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
| A repeated with live settings | 0 | ≈14 | — |
| B: other 80 questions | 15 | ≈27 | — (two batches of 40, ≈₹13.5 each) |
| C: both fixes, 120 questions | 15 | ≈40 | reuse steps A–B passages, rerun only the answer and its checks: ≈28 |
| D: fix 2 alone, 120 questions | 15 | ≈40 | drop it (an ablation, not needed for H6): 0 |
| E–F: check 360 local answers + closed-book | 30 | ≈52 | skip the answer-relevance judge: ≈39 |
| Release check before deploy | 15 | 15 | — |
| **Total still to spend** | 90 | ≈188 | **≈123** |

Approved and unspent: about ₹76 (₹1.54 of step A's ₹15 is left). The cheaper path
needs about ₹47 more, asked step by step.
