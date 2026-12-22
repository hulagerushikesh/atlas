# Reusing an answer for someone with different access: Atlas next to two 2026 papers

*Atlas research note, 2026-12-22. ₹0: no new runs. The Atlas numbers come from the
measurements in [company-scale.md](../company-scale.md) §7 and §9 (2026-11-19 and
2026-11-24, about ₹1.5). The paper details come from their arXiv abstracts only, not
from the full texts.*

## The problem

A company's staff ask the same thing in many wordings: "is my wife's delivery
covered?" and "maternity cover for spouse" need one answer, built from the same two
paragraphs. Paying the model twice is waste, but serving a stored answer is risky in
two different ways:

- **Wrong answer.** Two questions can look alike and still need different answers.
  The documents can also change after the answer was stored.
- **Leaked answer.** An answer built from a document that Priya may read must not
  reach Sam, who may not read it, just because Sam asked something similar.

Our literature review in December ([R0](r0-literature-review.md), line R3) found that
both risks had been published on in 2026, so we dropped our planned study and wrote
this note instead.

## The two papers

**GroundedCache** (Shah, Duke, May 2026, [arXiv 2605.27494](https://arxiv.org/abs/2605.27494))
deals with the *wrong answer* risk. It serves a stored answer only when four checks
pass:

1. the questions are similar;
2. the two searches found overlapping evidence;
3. the source versions are still valid;
4. the freshly found evidence supports the stored answer word for word, or a model
   judge says it does.

The paper calls check 4 the one that carries the safety. Using two public question
sets and 12,000 model answers, it reports wrong stored answers falling from 15–35% to
0% on HotpotQA, and from 51.5% to 1.5% when documents change in mtRAG. It does not
cover who may read what.

**Permission-Aware Answer Caching** (Kher, Nov 2026, [arXiv 2612.11779](https://arxiv.org/abs/2612.11779))
deals with the *leaked answer* risk. Each stored answer records which sources it came
from. Before an answer is served, the cache checks the asker's current access against
those sources and generates a fresh answer if the check fails. A change in access
invalidates the stored entries. It promises zero unauthorised answers "by
construction", provided the source record is complete. The results are from a
simulation, and the abstract gives no numbers.

## What Atlas built (November 2026, switched off live)

Atlas serves a stored answer only when all four of these hold:

| Atlas check | Closest match in the papers |
|---|---|
| The new search shares at least 3 of its top 5 passages with the stored one | GroundedCache check 2 |
| The two questions are close in meaning (cosine at least 0.88) | GroundedCache check 1 |
| The asker may read **every** passage the stored answer was built from, checked at the moment of serving | Kher's rule, almost exactly |
| A short model check says the stored answer answers the new question | Neither paper in this form; GroundedCache's optional judge is the nearest |

There are two further rules:

- **Expiry.** Stored answers belong to one sheet at one version. Any change to the
  sheet's documents or their access starts a new version, so every older answer can
  no longer be found. This plays the role of GroundedCache's version check and Kher's
  invalidation, in one rule.
- **What gets stored.** Only answers that passed Atlas's faithfulness check are kept.
  The source record lists every passage given to the model, not only the ones it
  cited, so Kher's "complete record" condition holds for the documents.

**Measured** on the DuckDB manual: 15 stored questions, 45 rewordings and 210 pairs of
unrelated questions. **53% of rewordings got the stored answer, and 0 of 210 unrelated
pairs did.** The permission tests also pass with reuse switched on and the model
check rigged to always say yes. Access therefore never depends on the model.

## Where Atlas agrees, and where it differs

- **Same answer to the hard part.** Kher and Atlas reached the same rule
  independently: check the asker against the answer's sources, not against the
  question. Atlas first wrote the rule down on 2026-11-19 (company-scale.md §5) and
  built it on 2026-11-24. Kher's paper appeared on 2026-11-21. We did not know of it
  and claim no priority: theirs is the published version.
- **Atlas does both jobs in one gate.** GroundedCache leaves out permissions, and Kher
  leaves out correctness. Atlas needs both, because a company sheet has both risks at
  once.
- **Atlas has no support check against fresh evidence.** GroundedCache's key check
  re-reads the new evidence against the stored answer. Atlas relies on expiry
  instead: if any document changes, nothing old is served. That is safer when
  documents change and wasteful when they change often. Atlas also gives up the
  protection that check offers once the sheet is stable.
- **Our model check failed twice in instructive ways.** At first it rejected correct
  DuckDB 2.0 answers because 2.0 is newer than the model. In two runs it also let one
  hard pair through: "install and load in one statement?" against "is new syntax
  available right after LOAD?", with a meaning score of 0.871. Raising the meaning bar
  to 0.88 closed that gap on this set. GroundedCache's finding that a word-level
  support check carries the safety fits with this: a model judge should never be the
  only lock.
- **Attacks are untested.** A third 2026 paper ([Zhang et al., ICML 2026, arXiv 2601.23088](https://arxiv.org/abs/2601.23088))
  hijacked 86% of answers in caches that match on question similarity, using crafted
  questions. Atlas also requires shared passages and a fit check, which should make
  this harder. We have not tested it.

## What this note does not show

The Atlas numbers come from one manual, 15 questions and rewordings that Claude
wrote, not real employees. The 0.88 bar was tuned on that same set, so the next pair
that fools the judge may score 0.89. Reuse stays off on the live site until real
users' questions exist to measure it on. The papers are compared from their
abstracts only, and none of their code was run.
