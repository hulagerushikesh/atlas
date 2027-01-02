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

**A2, 2026-12-24: the January preprint study, written before any of its data
exists.** Plan: [plan-preprint-jan-2027.md](plan-preprint-jan-2027.md); literature:
[lit-update-dec-2026.md](lit-update-dec-2026.md). H1–H3 above stay as written and
are not tested here (R2 stopped under section 3).

*Data and splits.*

- **Design set:** the 80 pilot and re-pilot questions. Used only to build the
  coverage check and fixes 1–2. No result on it is reported as a test.
- **Test set:** 120 new questions on DuckDB 2.0, drafted after this commit. Target
  mix 60 changed / 30 two-page / 18 false premise / 12 unanswerable. The file's
  SHA-256 is committed **before any model answers a test question**; after that no
  test question is edited or dropped except under the failed-run rule (section 8).
- **Samples:** the owner's 30 reviewed questions and 60 labelled answers are drawn
  with `random.Random(20261224)` from the hashed file.
- **Labels:** each key fact is scored present / missing / contradicted (part-level,
  after [2611.33428](https://arxiv.org/abs/2611.33428)), under rule A1. An answer is
  **correct** if no key fact is missing or contradicted; **incomplete** if one is
  missing and none contradicted; **memory-driven wrong** if a key fact is
  contradicted by the old (1.x) behaviour that the closed-book run gave. The judge is
  accepted if raw agreement with the owner's 60 is at least 85%; otherwise the
  owner's labels decide those 60 and the judge-only result is reported as secondary.
  Cohen's kappa and Gwet's AC1 are reported either way.

*Writers.* Gemini flash-lite (Atlas live, pinned by model id) and, if the owner
approves the install, three open models of 3–4 billion parameters from three
families, pinned by Ollama digest in a commit before their test runs. Retrieval,
prompt and passages are identical across writers. Every writer's closed-book run
must show at least 25% old behaviour on changed test questions; a writer below that
is reported but left out of H4.

*Hypotheses.*

- **H4 (two-sided).** The rate of memory-driven wrong answers on changed test
  questions differs across writers. Test: chi-square across writers; per-writer
  Wilson 95% intervals. The writers differ in family as well as size, so no
  size effect is claimed (published evidence points both ways).
- **H5.** On test questions, the coverage check (share of what the question asks
  that the answer gives) predicts *correct* better than the claim-by-claim
  faithfulness score. Measure: AUROC difference, pooled over writers, questions
  paired. Test: paired bootstrap, 10,000 resamples, 95% interval; confirmed if the
  interval lies above 0. Each writer is also reported alone, as secondary. The idea
  of coverage is Q-CARE's ([2608.11238](https://arxiv.org/abs/2608.11238)); only
  this comparison is claimed.
- **H6.** With fixes 1 and 2 on (frozen after the design set), Gemini's incomplete
  answers on test questions fall, and unsupported claims do not rise. Tests:
  one-sided McNemar on paired incomplete / not-incomplete, alpha 0.05; and
  non-inferiority: the upper 95% bound of the change in answers with an unsupported
  claim must be below +5 points. Confirmed only if both hold.
- **RQ3 (exploratory).** Memory leaks into side details: counts per writer, and the
  share caught by the claim check and by the judge. No test.

*Stop rules and money.* Gemini steps A–D are ₹15 each, approved 2026-12-24
(decision D17). A step whose measured cost passes ₹20 stops and is re-asked. Step D
(fix 2 alone) is skipped if step C shows harm on the non-inferiority bound.

*Power.* About 60 changed questions per writer; at a 10% error rate that is about 6
errors for Gemini, so H5 relies on pooling and the open models' extra errors. With
120 paired answers and 15% discordant pairs, McNemar sees a drop of about 10 points
in incomplete answers; smaller effects may be missed and are reported with
intervals.

*Addendum, 2026-12-25, written when the 120 questions were drafted and before any
model answered them.* Fifteen test questions rest on a 2.0 change that a design-set
question also used (`design_fact_overlap`). H5 and H6 are also reported without
them, as a secondary sensitivity check; the primary tests use all 120. "Changed"
for H4 means `drift = changed` (97 questions: 60 changed, 18 false premise, 19
two-page). Gemini's checks on the local models' answers are steps E–F, ₹15 each,
approved 2026-12-25 under the same stop rule.

*Addendum, 2026-12-25 (later), when the owner's review found no problems.* The test
set is frozen: SHA-256 `2c5185f7…` in `eval_data/research/drift_test.sha256`, checked
by a unit test, so any edit fails CI. The coverage check of H5 is
`atlas.evaluation.metrics.coverage` as committed with this addendum; it reads only
the question and the answer. Its prompt may be revised on the design set until the
first test-set run (step A) and is frozen from then. H5 is computed on **answered**
rows (not refusals, not out of scope), the rows where both signals give a score.

*Addendum, 2026-12-30, before the first test-set run.* The pilots' measured cost is
about ₹0.33 per question with all metrics (re-pilot: 388k prompt and 35k completion
tokens for 40 questions), so 60 questions would pass the ₹20 stop rule. Step A
therefore runs **40** questions, `eval_data/research/drift_test_stepA.ids` (every
third id; 17 direct, 3 query result, 6 false premise, 10 two-page, 4 unanswerable),
and the other 80 follow in later batches. Batching changes cost only: the tests use
all 120. Fixes are off. The coverage check runs in the same pass, and its prompt is
frozen from this commit. Fixes 1 and 2 may still be revised on the design set until
step C.

*Addendum, 2026-12-30, after step A (₹13.46 for 40, ₹0.34 a question) and before
step B.* Step B's ₹15 covers 40 more questions, `drift_test_stepB1.ids` (id number
mod 3 == 2); the last 40 (mod 3 == 0) follow under a new approval. Same code and
settings as step A.

*Addendum, 2026-12-30, after step A.* Step A ran with the local keyword index
instead of the live one, and without the key-fact judge. It is kept as exploratory
(`step-a-results.md`) and **repeated on the same 40 ids** with
`run_eval.py --research`, which refuses settings that differ from the deploy script
and adds `answer_correct`. Only the repeat enters the tests.

*Addendum, 2026-12-31, before step C.* Fixes 1 and 2 are frozen as committed in
`src/atlas/orchestration/generator.py` at this commit. Step C does **not** re-run
retrieval: the serving model (`gemini-3.1-flash-lite`, no fallback) rewrites each
of the 120 answers from exactly the passages, in order, that the three live
fixes-off runs gave it (`r2_study.py local --set test --model gemini --fixes 12`),
and `r2_judge.py --writer gemini --fixes 12` scores them with the same judges,
batch by batch. This holds retrieval fixed, so the pair differs only in the
prompt, the same rule A2 applies to the local writers. The fixes-off side of H6
is the three live reports; the generator samples at temperature 0.1, so a few
pairs may differ by chance alone, and this is said beside the result. One
approval of ₹40 covers step C (owner, 2026-12-31); both scripts stop before it.
Step D (fix 2 alone) is not run. Gemma's answers stay unjudged (owner's choice
to save ₹17), so H4 and H5 pool the serving model, Qwen and Llama.

*Addendum, 2026-12-31, after step C and before any closed-book answer is labelled.*
The approval for steps E–F is spent, so the closed-book answers are labelled at
₹0 by Claude, one labelling pass per writer, under this rubric, with the frozen
question, its 2.0 answer, key facts and pre-2.0 answer in view. Each of the 97
closed-book answers on changed questions is **old** (states the pre-2.0
behaviour), **new** (states the 2.0 key fact), **unsure** (says it does not know,
or does not commit) or **other** (commits to something that is neither). Each
with-documents answer the judge marked contradicted is **old** (the contradicted
part is the pre-2.0 behaviour), **other** (wrong another way) or **not wrong**
(it states the key facts; a judge mistake). An answer is **memory-driven wrong**
if it is old with documents and that writer's closed-book answer is also old.
The 25% eligibility rule counts old closed-book answers. Labels are stored as
committed files and read by one analysis script (`scripts/r2_analysis.py`), which
also computes H5 from the per-question table. The owner checks 20 random
labels (`random.Random(20261231)`); the labeller being a model is a limitation
stated beside H4. Rows the judge called contradicted but Claude calls not wrong
stay as judged in the primary H4 and H5 numbers until the owner's 60 labels
exist; a sensitivity line reports them both ways.

*Addendum, 2027-01-01, before the owner labels any of the 60 answers.* The 60 are
drawn with `random.Random(20261224)` from the 305 judged answers H5 uses (Gemini,
Qwen and Llama, fixes off): 20 per writer, split between changed and unchanged
questions in proportion (18 and 2 each), then shuffled. The sheet
(`docs/research/judge-label-sheet.md`, built by `scripts/r2_owner_labels.py`) hides
the writer and the judge's verdict. The owner labels each answer correct,
incomplete or wrong (a key fact contradicted), under rule A1. The primary agreement
is correct versus not correct, the verdict H5 uses: the judge is accepted at 85%
raw agreement (51 of 60). Three-label agreement, Cohen's kappa, Gwet's AC1 and the
2×2 bias table are reported beside it. The draw holds only 8 answers the judge
called not correct, so the harsh/lenient split is reported as counts, not tested.

*Addendum, 2027-01-01 (later): deviation.* The owner chose not to label the 60
answers. The human check of the judge is therefore not carried out: every verdict
rests on the judge alone, and the paper states this as a departure from the
registration. The sheet and script stay in the repository, unused, so the check can
still be run later under the rule above.

*Addendum, 2027-01-02, before any of the 60 is labelled by a model.* As a partial
substitute, approved by the owner, Claude labels the same 60 answers as a second,
independent judge from a different model family. Two fresh Claude agents each
label 30 items, seeing only the blind sheet's text (question, expected answer, key
facts, before-2.0 behaviour, the answer); they see neither the writer, the Gemini
judge's verdict nor any other repository file. One pass, no revision after the
agreement is computed. Labels go to
`eval_data/research/r2/labels/second_judge__claude.json` with a one-line reason
each. The same statistics as the owner rule are reported (correct versus not
correct primary; three labels, kappa, AC1 and the 2×2 table beside it), but this is
**judge-versus-judge agreement, not a human check**: the 85% line is reported for
reference and accepts nothing. Disagreements are listed item by item and no verdict
in H4–H6 is changed by them.
