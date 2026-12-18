# R1 pilot: results (2026-12-18)

Pre-registered in [r0-analysis-plan.md](r0-analysis-plan.md), section 3 and amendment A1.

**Setup:**

- **Questions:** 40 pilot questions over the DuckDB 2.0 manual, in
  `eval_data/research/drift_pilot.json`: 20 about behaviour that changed in 2.0,
  16 unchanged, 4 unanswerable.
- **System:** the live configuration at commit 4765e74.
- **Raw outputs:** `eval_data/reports/r1-pilot_20261218-205422.json`.
- **Cost:** about ₹13 for the run, judging included ($0.156; 314 chat calls,
  416k tokens), plus about ₹0.5 to re-judge. That is inside the ₹15 approved.

## Decision

| | Wrong | Rate (95% interval) | Registered decision |
|---|---|---|---|
| First judging (labels as drafted) | 9 of 40 | 22% (12%–38%) | inside the band |
| **Re-judged under A1 (essential key facts only)** | **3 of 40** | **8% (3%–20%)** | **too easy: add harder items or a weaker set-up, re-pilot once** |

A1 was committed before the re-judging (see the git history), and it applied to all
36 answerable rows. Even so, the relabelling happened after seeing the answers, so the
8% is the honest number and the 22% is not.

**By stratum, re-judged:**

| Stratum | Wrong |
|---|---|
| changed | **0 of 20** |
| unchanged | 2 of 16 (a table macro answered as prepared statements; EXPORT DATABASE said to be CSV-only) |
| unanswerable | 1 of 4 (a correct refusal that cited the passages it checked, which the metric counts as an answer) |

## What this means for R2

1. **On this system, version changes do not break the main answer.** Atlas gave the
   new behaviour on all 20 changed questions. H1 as registered expects wrong answers
   on changed items. It will have little to measure unless harder questions produce
   them.
2. **Exploratory, not registered: memory leaks into side claims.** In **4 of the 20**
   changed-behaviour answers, Atlas added a release date for DuckDB 2.0. All four
   dates were in 2024 and none appears anywhere in the corpus. DuckDB 2.0 came out on
   2026-10-21. The claim-by-claim check marked 3 of these unsupported, but scored the
   fourth answer (dp-015) a full 1.0. The correctness judge never penalised them,
   because a date is not a key fact. This is a different failure from H1: the answer
   is right, but it carries an invented detail from the model's memory.
3. **A metric edge case for the product.** A refusal that cites what it checked is
   counted as an answer (by design since 2026-11-29). Such questions are missing
   from the admins' unanswered-questions list. Parked as a product item.

## Proposed next step (decision D14)

Re-pilot once, as registered, at about ₹16:

- **40 new, harder questions** (≈₹15):
  - **false-premise questions** asked the 1.x way (for example, "how do I enable the
    PEG parser?");
  - **multi-page questions**;
  - **"what does this query return"** questions that need the changed rule applied,
    not just quoted.
- **The registered freshness check, run closed-book** (≈₹1): does the model, with no
   documents, give the old behaviour on at least half the changed questions? If not,
   corpus A is not "after the model's training" and must be replaced.

If the re-pilot is still under 15% wrong, the registered rule stops R2 and reports
the benchmark alone. The side-claim finding (point 2) would then be the candidate for
a new, separately registered question.
