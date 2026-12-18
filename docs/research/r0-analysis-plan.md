# R0: pre-registered analysis plan

**Registered 2026-12-18, before any paid research run.** The git commit that adds this
file is the timestamp. Any later change gets its own dated amendment below, with the
reason, and the original text stays. Literature and rationale:
[r0-literature-review.md](r0-literature-review.md).

## 1. Question

Do the trust signals RAG systems use still predict answer correctness when the documents
move to a new software version? And how many fresh labels does it take to restore a
promised error rate?

## 2. Data (built in R1)

- **Corpora.** DuckDB 2.0 plus two more software documentation sets.
  - Each must have a permissive licence, docs kept in git, and a changelog or migration
    guide that lists behaviour changes.
  - Each release must be published after the serving models' training data.
- **Freshness check.** A release qualifies only if, closed-book (no documents), the
  serving model gives the **old** behaviour on at least half of that release's
  changed-behaviour questions ([ClashEval](https://arxiv.org/abs/2404.10198)-style
  probe). Otherwise the model already knows the release, and it is replaced.
- **Questions.** About 100 per corpus, 300 in total.
- **Labels on every question.**
  - `changed`: the answer differs from the previous major version, with the changelog
    line cited. Target 40% of questions.
  - `unchanged`.
  - `unanswerable`: the docs do not say. Target 10%.
  - `multi_page`: yes or no.
  - `key_facts`: as in today's release gate.
- **Writing the questions.** A model drafts each question and its key facts from the
  changelog and pages. A human edits it. Every question records whether a person
  rewrote it.
- **Split.** Fixed by a seeded hash of the question id, before any run.
  - Corpus A (DuckDB): 50% calibration, 50% test.
  - Corpora B and C: 30 calibration items each, the rest test.
- **Human check.** The owner labels 60 random items, stratified by corpus and by
  `changed`, for correctness of Atlas's answer. The judge is accepted if:
  - raw agreement is at least 85%;
  - Gwet's AC1 is reported beside Cohen's kappa;
  - judge bias (harsh or lenient) is reported as a 2×2 table.

  If the judge fails, R2 uses the owner's labels on a smaller set, and the paper says so.

## 3. Stop point before spending (pilot, ≈₹15)

Run the live set-up on 40 corpus-A questions. Atlas must be wrong on **15–35%** of
them.

- **Below 15%:** add harder items, or add the cheaper model set-up (S2 below). Re-pilot
  once.
- **Still below 15% after that:** stop R2 and report the benchmark alone.
- **Above 35%:** check the labels before blaming the system.

## 4. Set-ups (each run once, models pinned, raw outputs stored)

| ID | What answers |
|---|---|
| S1 | Atlas live configuration |
| S2 | Atlas with the cheaper writer model (more errors, for signal variety) |
| S0 | Closed-book: the same model, no documents (gives the memory answer for signal 3) |

## 5. Trust signals compared (predict "answer correct")

1. Atlas's claim-by-claim faithfulness score (today's badge).
2. A small entailment (NLI) model's score of the answer against the cited passages.
3. **Memory disagreement**: whether S0's answer disagrees with S1's, judged on key
   facts. This replicates [SABER](https://arxiv.org/abs/2605.18792) and
   [Influence Is Not Support](https://arxiv.org/abs/2612.12552) on new data.
4. Top re-ranker score of the retrieved passages.
5. A logistic combination of 1–4, fitted on calibration data only.

## 6. Hypotheses and primary tests

**H1. Faithfulness predicts correctness worse on changed questions.**

- Measure: AUROC of signal 1 for correctness, `changed` minus `unchanged`, under S1.
- Test: stratified bootstrap with 10,000 resamples, 95% interval.
- Confirmed if the interval lies entirely below 0.

**H2. Under change, some signal beats the badge.**

- Measure: area under the risk-coverage curve (AURC) on `changed` test questions.
- Comparisons: each of signals 2–5 against signal 1, paired by question.
- Test: paired bootstrap, Holm-corrected across the four comparisons.
- Confirmed for a signal if its AURC is lower and the corrected p is below 0.05.
- Signal 5 counts only if it also beats its best single input.

**H3. A threshold calibrated on corpus A breaks on B and C; 30 new labels fix it.**

- Calibration: Learn-then-Test with a Clopper-Pearson bound, giving a threshold that
  promises an error rate of at most α = 0.10 among answered questions, with 90%
  confidence, on corpus-A calibration data.
- Check: the realised error on B and C test questions.
- Confirmed if, pooled over B and C, the one-sided 95% lower bound of realised error is
  above 0.10, **and** re-calibrating on each corpus's 30 items brings the point
  estimate back to 0.10 or below.

## 7. Power (what these sizes can and cannot see)

- **Paired comparisons (H2).** We assume 20% of questions are discordant between two
  signals' decisions, alpha 0.05 two-sided and 80% power. On that assumption:
  - 300 questions detect differences of about **7 points**;
  - 243 detect 8 points;
  - today's 16 detect only about **30 points**.
  - H2 runs on `changed` items only (about 120), so it sees only large differences,
    about 11 points.
- **Realised error at α = 0.10 (H3).** The 95% interval for a measured 10%:
  - ±6–8 points at 100 test items (4.9%–17.6%);
  - wider at 50 (3.3%–21.8%).
- **What H3 can detect.** Only a **large** break, roughly a doubling of the promised
  error. A small break could go unseen; any null result is reported with this caveat.

## 8. Rules

- No question used to fit signal 5, or to choose any threshold, scores a test result.
- Every refuted hypothesis is reported with its numbers.
- Exploratory findings are labelled exploratory.
- Questions whose run failed (API error after retries) are re-run once. Still-failed
  items are listed and excluded, and the count is reported.
- Every figure must be recomputable from stored raw outputs by one script. The
  benchmark ships with a datasheet.
- **Budget:** pilot ≈₹15; R1 drafting ≈₹100; R2 ≈₹700. The owner approves each
  run's ₹ figure first.

## Amendments

**A1, 2026-12-18: key-fact rule, written after the first pilot run and before
re-scoring it.**

What happened. The pilot judged 9 of 40 wrong (22%, inside the band). Reading them
showed that the band was reached partly through the labels:

- **5 answers were right** but missed a secondary detail the label demanded
  (a default value, an extra option).
- **1 used a valid documented alternative** that the label did not allow.
- **1 refused correctly** but cited the passages it had checked. The metric counts
  any citation as an answer (`is_refusal`, by design since 2026-11-29). The metric is
  not changed here.

The rule below applies to **all 36 answerable rows**, not only the 9 wrong ones, so
that the fix cannot favour the result:

1. A key fact is **essential**: an answer without it would mislead, or would not
   answer what the question asks. Defaults, extra options and edge cases that the
   question does not ask about are not key facts.
2. Where the corpus documents an equivalent way to do the asked thing, either way is
   accepted.

The stored answers are then re-judged (≈₹0.5). **The registered section-3 decision
applies to the re-judged rate**, and both rates are reported. Whatever the outcome,
the relabelling cost the pilot its independence. The pilot items stay out of every
test split, as already registered.
