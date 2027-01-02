# Two-week plan: preprint and LinkedIn post, second week of January 2027

*Drafted 2026-12-23 for the owner. Status: **approved 2026-12-24 (D17, ≈₹60 spend); A2 registered;
local-model install still to confirm** in `planning/PLAN.md`. Effort: about 5 hours a day, 23 Dec to 8 Jan, with 25 Dec and
1 Jan off. That is 13 working days, or about 65 hours of Claude's time. The owner's
time is about 8 hours, listed in §7.*

## 1. The paper in one paragraph

**Working title:** *Faithful but Incomplete: What RAG Trust Signals Miss When the
Documents Are Newer Than the Model.*

Our two pilots (80 questions over the DuckDB 2.0 manual, released after the model's
training data) found three things:

- Retrieval overrode the model's memory on the main answer: wrong answers from memory
  fell from 55% with no documents to 0 of 49 with retrieval.
- The real failures were answers that **said too little**. The faithfulness badge
  scored every one of them 1.0.
- Memory **leaked into side details**, for example invented release dates in 6 of 49
  answers.

The paper turns these observations into tested claims. It uses a larger, held-out
question set, more than one model, a check that catches omissions, and two fixes
measured before and after. Our earlier result was "too accurate to study". It becomes
the finding itself: under version change, the risk moves from *wrong* answers to
*incomplete* answers, and today's trust signals are built for the wrong one.

**Venue:** an arXiv preprint (cs.CL, cross-listed to cs.IR), 6–8 pages in the ACL
format, with the benchmark and code released. A workshop submission can follow
later; nothing in this plan depends on one.

## 2. Research questions and hypotheses

These are registered as **amendment A2** to [r0-analysis-plan.md](r0-analysis-plan.md)
*before* any new data is collected. A2 is committed and dated in git; the original
H1–H3 stay as written.

| | Question | Hypothesis (A2) | Primary test |
|---|---|---|---|
| RQ1 | Does retrieval still override memory on smaller, weaker models? | **H4 (two-sided, per A2).** Memory-driven wrong answers on changed questions differ across the 4 writers; the literature points both ways on size | Rate per model with Wilson intervals; chi-square across writers |
| RQ2 | Can a cheap check see what the faithfulness badge cannot? | **H5.** An "asks / gives" coverage check predicts correctness better than the faithfulness score (AUROC) | Paired bootstrap, 10,000 resamples, on held-out questions |
| RQ3 | Where does memory leak, and which check catches it? | Exploratory (too few events for a test); reported as counts per model | Descriptive, labelled exploratory |
| RQ4 | Do two fixes help without harm? Fix 1 answers the supported part instead of refusing; fix 2 strips unsupported side details | **H6.** Fewer incomplete answers on held-out questions, and no rise in unsupported claims | McNemar test on paired answers, plus a non-inferiority bound for unsupported claims |

**The "asks / gives" check** reuses a prompt Atlas already ships. The answer-reuse
gate makes the model write out what a question asks and what an answer gives (see
[note-permission-safe-reuse.md](note-permission-safe-reuse.md)). Turned on Atlas's
own answers, the same prompt becomes an omission detector. The day-1 literature check
([lit-update-dec-2026.md](lit-update-dec-2026.md)) found the idea is Q-CARE's
(COLM 2026); the paper claims only the comparison with faithfulness.

**Power, said up front.** At an error rate of about 10%, 120 held-out questions give
about 12 errors on Gemini. AUROC intervals will be wide. The smaller local models
should make more errors, which gives H5 more to work with; the plan's earlier "S2:
cheaper model" set-up had the same aim. Any result that is not significant is
reported with its interval, not dropped.

## 3. Data

- **Questions.** The 80 pilot questions become the **design set**: they are already
  seen, so they are used only to build the fixes and the check. **120 new questions**
  become the **held-out test set**. Claude drafts them from the DuckDB 2.0 changelog
  and pages, and the owner reviews a random 30.
  - Target mix: 50% changed behaviour, 25% spanning two pages, 15% false premise, 10%
    the manual cannot answer.
  - Every question records whether a person rewrote it.
- **The split is frozen by a seeded hash**, committed before any test-set run. No
  test question is looked at while building the fixes.
- **Labels.** The primary judge is the same one as in the pilots, under the key-fact
  rule A1. The owner labels 60 random answers by hand. The judge is accepted at 85% or
  higher raw agreement, with Cohen's kappa and Gwet's AC1 reported as registered.
- **Models (writers).**
  - Gemini flash-lite, Atlas's live model.
  - Three small open models run **on this Mac at ₹0** through Ollama (3–4 billion
    parameters, which fit in 8 GB). All were trained before DuckDB 2.0 came out; this
    is checked closed-book, as registered.
- **Local writers, installed and pinned 2026-12-25** (Ollama 0.40.25, all Q4_K_M):
  `llama3.2:latest` (3.2B, digest `a80c4f17acd5`), `qwen2.5:3b` (3.1B, `357c53fb659c`),
  `gemma3:4b` (3.9B, `68ceab7e468a`). Each read a 6,500-token prompt and answered in
  23–36 s on the 8 GB Mac, so 360 test answers take about 3 hours per pass. Runs must
  set the context window to 8,192 tokens; the server's default may cut long prompts.
  **The laptop is shared with other work (D-0120, 2026-12-25): every local run is
  asked first, with its time and memory, and runs only when the owner says it is free.**
- **Stretch, decided on day 6:** a second documentation set released after the
  models' training data, to show the result is not specific to DuckDB. About ₹21 more.
  Skipped if week 1 runs late; then it is listed as a limitation.

## 4. Week by week

### Week 1: build the evidence (23–31 Dec)

| Day | Research (Claude) | Development (Claude) | Owner |
|---|---|---|---|
| Wed 23 | Literature update: Nov–Dec 2026 papers on knowledge conflict and answer completeness. Decide whether "asks / gives" is new | — | Decide D17 (10 min). Create an arXiv account and check whether you need an endorsement (30 min) |
| Thu 24 | Write and commit amendment A2 (H4–H6, splits, stop rules) **before any new data** | ~~Install Ollama and 3 small models; let Atlas use a local writer model~~ done 25 Dec (`scripts/r2_study.py local`) | — |
| Sat 26 | ~~Draft the 120 new questions~~ done 25 Dec: `eval_data/research/drift_test.json`; review sheet `test-set-review.md` | ~~Build the "asks / gives" coverage check~~ done 25 Dec as an evaluation metric (`coverage`), not in the live answer path | ~~Review 30 sampled questions~~ done 25 Dec: no problems |
| Sun 27 | ~~Freeze the test split; smoke-run 10 design questions per local model~~ done 25 Dec: frozen; 30 answers, median 10 / 21 / 46 s (Qwen / Llama / Gemma); 7 of 30 copied the date in the generator prompt's example (exploratory, design set) | ~~Fixes 1 and 2 behind switches, tuned on the design set only~~ built 30 Dec, off by default; first tuning pass with Qwen in `fixes-tuning-design.md` (unsupported dates 19 → 0 of 77) | — |
| Mon 28 | ~~**Paid step A, ₹15:** Gemini on 60 test questions.~~ run 30 Dec on 40 (₹13.46, ₹0.34 a question) but with the wrong keyword index, so exploratory; repeated with live settings the same day (₹13.49): 33 correct, 1 incomplete, 1 contradicted, 1 routed out. `step-a-results.md` has the re-forecast. Measure the real cost and re-forecast the rest | Store every raw output; script for the per-question tables | — |
| Tue 29 | **Paid step B, ₹15:** the other 60, plus closed-book. *(30 Dec: all done in two batches, ₹14.12 + ₹13.44; closed-book done for the 3 local models, ₹0; Gemini closed-book done, ≈₹0.99; local models with passages done 31 Dec, ₹0.)* Local models on the test set (₹0, overnight) | Analysis script: every number in the paper rebuilt by one command | — |
| Wed 30 | Judge all answers. Measure agreement with the owner's labels | Figures: risk-coverage curves, error types per model | ~~Label 60 answers by hand (2 h)~~ *(1 Jan: sheet built, then skipped by the owner's choice; the paper says the judge is unchecked)* |
| Thu 31 | ~~Primary tests for H4 and H5~~ done 31 Dec (`a2-results.md`): H4, H5 and H6 all not confirmed; coverage beats faithfulness for Gemini only, so the reframing is proposed. **Checkpoint:** if results contradict the pilots, reframe the paper and still publish (a negative result is a result) | Buffer for friend feedback on "bring your own documents" | — |

### Week 2: test the fixes, write, publish (2–8 Jan)

| Day | Research (Claude) | Development (Claude) | Owner |
|---|---|---|---|
| Sat 2 | **Paid steps C and D, ₹15 each:** fixes on the 120 test questions, giving H6. *(31 Dec: step C done on the same passages, ≈₹23.91 of ₹40; H6 not confirmed: incomplete 6 → 8, unsupported claims 4 → 1. Step D not run; Gemma left unjudged.)* | Freeze the fixes (no changes after this run) | — |
| Sun 3 | ~~Write method and results~~ full first draft done 31 Dec in LaTeX (`docs/research/paper/`, 7 pages, new framing D-0220); open items marked TODO in red | Reproducibility package: data card, licences, one-command rebuild | — |
| Mon 4 | Write introduction, related work and limitations *(31 Dec: related work rewritten from the main text of Q-CARE and Mohammadi (appendices not read; only verbatim numbers used); all 2026 references checked on arXiv)* | ~~If H6 shows no harm: ₹15 release check for the fixes~~ not needed: the fixes did not help, so they stay off | ~~Deploy the fixes~~ nothing to deploy |
| Tue 5 | Full draft in LaTeX. Claude does an adversarial "reviewer 2" pass *(done early, 2 Jan: verdict "major revision, fixable in text"; headline softened to "may depend", per-writer robustness rows, freshness shortfall, shared-judge and unregistered tests disclosed, H6 refusal harm stated, 5 references added; all numbers matched)* | Short source names and Qdrant version bump in the quickstart (small fixes) | — |
| Wed 6 | Revise from the review | Draft the LinkedIn post and one figure for it | Read the draft and mark anything unclear (1.5 h) |
| Thu 7 | Final checks: every number re-run from stored outputs; references verified | Tag a release; publish the benchmark on GitHub | **Submit to arXiv** from your account before its 14:00 US Eastern cut-off (30 min) |
| Fri 8 | Buffer | Buffer | Record the 90-second video (script ready), optional (1 h) |
| Tue 12 | Preprint live (arXiv usually announces 1–2 working days after submission) | — | **Post on LinkedIn** (30 min) |

## 5. Money

| Step | ₹ | Stop rule |
|---|---|---|
| A: Gemini, 60 test questions | 15 | If the real cost is over ₹20, stop and re-ask before B |
| B: Gemini, 60 more plus closed-book | 15 | Same |
| C and D: fixes on the 120 test questions | 30 | Skip D if C already shows harm |
| Release check before deploying the fixes | 15 | Only if H6 shows no harm |
| E and F (approved 2026-12-25): Gemini's checker and judge on the local models' 360 test answers, plus their closed-book answers | ≈30 | Same rule as A. The models themselves cost ₹0; checking their answers does not |
| Local models, analysis and writing | 0 | — |
| **Total** | **≈₹105** (≈₹90 approved; the release check ≈₹15 still to ask) | Every step is asked with its figure first |

**The ₹0 version** also exists: use only the 80 pilot runs plus the local models. It
gives a weaker paper, with no held-out Gemini test set and no measured fix on Gemini.
It is publishable as a workshop-style short paper, but a reviewer would rightly call
the main claim untested on held-out data.

## 6. Risks

| Risk | Plan |
|---|---|
| arXiv asks a first-time author for an endorsement | Checked on day 1. Fallback: Zenodo (instant, with a citable DOI), then arXiv once endorsed. The LinkedIn date does not move |
| Too few errors for the AUROC tests | The local models add errors. Results that are not significant are reported with intervals; the claim is narrowed, not hidden |
| An 8 GB Mac is slow with local models | Run overnight with 3–4 billion-parameter models. If too slow, drop to 2 models |
| The judge disagrees with the owner's labels | Fall back to the owner's labels on the 60, as registered, and say so |
| Friend's feedback needs fixes | Buffers on 31 Dec and 8 Jan; the product wins if a real user is stuck |
| Using AI in the research | arXiv does not allow AI authors. The owner is the author; Claude's role is stated in a disclosure section |

## 7. The owner's time (about 8 hours over two weeks)

D17 (10 min) · arXiv account and endorsement check (30 min) · review 30 questions
(1 h) · label 60 answers (2 h) · deploy the fixes (10 min) · read the draft (1.5 h) ·
submit (30 min) · video (1 h, optional) · LinkedIn post (30 min).

## 8. What this paper will not show

- It covers one software manual, or two with the stretch.
- It uses questions written by one author with AI help, not by real users.
- It tests small open models and one commercial model, not the frontier models.
- It reports one system's behaviour, Atlas's. It shows where trust signals miss
  under version change on this system. It does not show that every RAG system
  behaves this way.
