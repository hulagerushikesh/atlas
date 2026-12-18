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

---

## Re-pilot (D14, same day): R2 stops

**Setup:**

- **Questions:** 40 harder questions in `eval_data/research/drift_repilot.json`,
  written under A1 and committed before the run:
  - 11 "what does this query return";
  - 11 false-premise, asked the 1.x way;
  - 8 multi-page;
  - 6 unchanged but hard;
  - 4 unanswerable.
- **Raw outputs:** `eval_data/reports/r1-repilot_20261218-211825.json`.
- **Cost:** about ₹13 ($0.151), plus under ₹1 for the closed-book check.

| | Wrong | Rate (95% interval) | Registered decision |
|---|---|---|---|
| Re-pilot | 5 of 40 | **12% (5%–26%)** | **still under 15%: stop R2, report the benchmark alone** |

**No relabelling this time.** One label is arguably loose: dr-028 asks which grammars
are *active*, but `duckdb_grammar_extensions()` lists the *registered* ones. It is
reported, not changed. One "wrong" is the same metric artefact as before (dr-037, a
correct refusal that cites passages). Read either way, the rate stays under 15%.

**Closed-book freshness check (registered, section 2): passed.**

- Asked with no documents, the serving model gave the **old** behaviour on **27 of
  49** changed questions (55%), the new behaviour on 18, and neither on 4.
- So DuckDB 2.0 does count as "after the model's training", narrowly.
- The 18 "new" answers are mostly guessable yes/no features ("is FETCH FIRST
  supported?").

## What the two pilots show together (80 questions)

1. **Retrieval overrides memory on the main answer.** Closed-book, the model gives the
   old behaviour on 55% of changed questions. With documents, Atlas gave a
   memory-driven wrong answer on **0 of 49**.
2. **The real failure mode is under-answering, not wrong answering.** Four of the five
   re-pilot errors were refusals or partial refusals:
   - a two-page question where retrieval found only one page (dr-023, dr-027);
   - a false premise that Atlas declined instead of correcting (dr-014);
   - a missing second fact (dr-028).

   The faithfulness score was **1.0 on every one of them**. A grounding check cannot see
   an answer that says too little.
3. **Memory leaks into side details.** **6 of 49** changed-behaviour answers (12%)
   carried an invented 2024 release date for DuckDB 2.0, absent from the corpus (real
   date 2026-10-21). The claim-by-claim check flagged 5 of the 6; the correctness judge
   flagged none.
   - This is the one place where a trust signal has real work to do on this system.
   - It is exploratory: about six events, not enough for a test.

## What follows (decision D15)

The registered rule has stopped the planned main study (R2). The options for the
owner are in `planning/PLAN.md` (D15). Points 1–3 are worth a short public note
whatever is chosen. Points 2 and 3 also give the product two concrete fixes:

- answer the part the documents support instead of refusing the whole question;
- strip unsupported dates and other side details from answers.
