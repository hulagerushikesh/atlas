# When the documents are newer than the model: what 80 questions showed

*Atlas research note, 2026-12-18. About ₹27 of model calls. Every number below can be
recomputed from the stored runs in this repository.*

## The question

Atlas answers questions about the DuckDB 2.0 manual. DuckDB 2.0 was released on
2026-10-21, after the training data of the model that serves Atlas. Several of its
behaviours changed in 2.0. For example, `X'CAFE'` is now binary data, where it used to
be text.

Our worry was simple. A model that "knows" the old behaviour might answer the old way
even when the retrieved passages say otherwise. It might also do it while the trust
badge says the answer is supported.

We registered the hypotheses and a stopping rule before spending anything
([analysis plan](r0-analysis-plan.md)). The main study would run only if Atlas got at
least 15% of a pilot set wrong, since a trust signal has nothing to predict on answers
that are all right.

## What we did

- **Two pilot sets of 40 questions each** over the manual:
  - 49 questions on behaviour that changed in 2.0;
  - 23 on behaviour that did not change;
  - 8 that the manual cannot answer.

  The second set was deliberately harder:
  - "what does this query return?" questions that apply a changed rule;
  - questions with a false premise, asked as a 1.x user would ("how do I enable the
    PEG parser?");
  - questions whose answer spans two pages.
- **The live configuration answered each question.** A judge checked each answer
  against the one or two facts it had to state.
- **The same model also answered each changed question with no documents**, to check
  that it really did not know DuckDB 2.0.

## What we found

**1. The model does not know the new version, but Atlas still gets it right.**

- With no documents, the model gave the old behaviour on 27 of the 49 changed
  questions (55%).
- With retrieval, Atlas gave a wrong answer from memory on **none** of the 49.
- On this system, retrieved passages override memory for the main answer.

**2. The failures are answers that say too little.**

- Atlas got 3 of 40 wrong in the first set and 5 of 40 in the harder one. Both are
  under our 15% bar, so the planned main study stopped, as registered.
- Most errors were refusals or half-answers:
  - a two-page question where retrieval found one page;
  - a false premise that Atlas declined instead of correcting.
- Its faithfulness score was 1.0 on every such answer. A check that every sentence is
  backed by a passage cannot notice what was left out.

**3. Memory leaks into side details.**

- In **6 of 49** changed-behaviour answers (12%), Atlas added a release date for
  DuckDB 2.0. Every date was in 2024 and none appears in the manual.
- The claim-by-claim check flagged 5 of the 6. The correctness judge flagged none,
  because the date was not what the question asked.
- This is the one place where we saw the model's memory get past retrieval.

## What we got wrong along the way

Our first labels demanded secondary details, such as a default value or an extra
option. That made 9 of 40 answers look wrong when only 3 were. We wrote a stricter
labelling rule, committed it before re-scoring, and applied it to every question.
Even so, the re-score came after we had seen the answers, so we report both numbers.
The harder set was labelled under the stricter rule from the start.

## Limits

- One manual, one model and 80 questions written by one author.
- A judge model checked correctness. No human review was done yet.
- The 6 invented dates are an observation, not a tested effect.

## What it changes in Atlas

Two product fixes follow:

- answer the part of a question the documents support, instead of refusing all of it;
- remove unsupported side details such as dates.

A study of invented details is the natural next research question. It waits for real
users' questions rather than more spending on written ones.

Data and code: [both pilot sets](../../eval_data/research/),
[full results](r1-pilot-results.md), [literature review](r0-literature-review.md).
