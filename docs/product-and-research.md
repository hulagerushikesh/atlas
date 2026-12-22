# Atlas: the product track and the research track

**Status: APPROVED by the owner 2026-12-18 (D12), with the Apache-2.0
licence.** Milestones and tasks are tracked in `planning/PLAN.md`; this note is
the design behind them.

The owner's direction, 2026-12-18: Atlas is mid-development, not finished.
Two tracks run side by side. One is a **product** people actually use. The other
is **research** good enough for an open benchmark, an open-source release or a
paper, whichever the results earn. This note plans both. Product owner and
analyst write sections 1–3. The research lead (PhD-level) writes sections 4–6.
Section 7 joins them.

---

## 1. Where the product really stands (product owner's view)

| What we have | What we do not have |
|---|---|
| Cited answers, evidence panel, trust badge, all live and measured (40 of 40 on the release test) | **A single regular user.** No outside question has come in since November |
| Sign-in, organisations, document permissions, Drive sync, audit, budgets, admin console, MCP server | A way for a stranger to use Atlas on **their own** documents without the owner handing out access |
| A public repository | **No licence file.** Legally, nobody may reuse the code yet |
| One demo manual (DuckDB 2.0) | Any evidence that anyone would pick Atlas over pasting files into a chatbot |

**The honest read.** We built enterprise features ahead of demand. The next
product work is therefore not more features. It is making Atlas **usable by a
stranger on their own documents** and measuring whether they come back. That
is also the cheapest way to find out what to build next.

## 2. Who it is for, first

| Persona | Job to be done | Proof they got value |
|---|---|---|
| **Developer or tech lead** with a pile of internal docs (runbooks, design notes, a vendor manual) | "Answer my team's repeat questions and show me where the answer came from" | Asks again within 7 days |
| **Self-hoster** (engineer who cannot send company docs to a website) | "Run it on my own machine or cloud, on my own model key" | Gets a cited answer on their own docs from a fresh clone |
| **Researcher or evaluator** | "Measure how far to trust a RAG answer" | Uses the benchmark or the trust check in their own work |

The enterprise buyer from `docs/enterprise-product.md` stays the long-term
target. We reach them through the first two personas, not by cold outreach.

**Product numbers we will track** (added to the admin console where missing):
time from sign-in to the first cited answer; share of people who ask on a
second day; share of answers given a thumbs down or "wrong source"; cost per
active person per week.

## 3. Product milestones (developer work)

Each milestone has a "done when" test, the same way M6–M9 did.

### P1. Bring your own documents (self-serve). ≈₹0 to build, capped spend live

A signed-in person creates a private sheet, uploads files or links a Drive
folder, and asks questions. No owner involvement.

- **P1.1** A "New sheet" flow in the console. Upload up to 20 files or 300 pages
  per person; types we cannot read (scanned PDFs, images) are named, not
  silently dropped.
- **P1.2** A free allowance per person (proposal: ₹3 a day, also under the
  site-wide ₹50 cap). When it runs out, a plain message, never an error.
- **P1.3** Onboarding: an empty sheet suggests three questions written from the
  person's own files.
- **P1.4** The product numbers from section 2 recorded, with no question text
  stored (the E4.2 rule stays).
- **Done when:** a person the owner has never briefed signs in, uploads their own
  files and gets a cited answer **within 5 minutes**. Checked by Claude with a
  fresh test account, then by one real outsider.

### P2. Run it yourself (open-source release). ₹0

- **P2.1** A licence chosen by the owner (recommendation: **Apache-2.0**, which
  is permissive and includes a patent grant). The full git history is scanned
  for secrets before it is announced.
- **P2.2** One-command local start: Atlas, a local search database and the
  sample DuckDB documents. The model key belongs to the user. An optional local
  embedding model gives ₹0 indexing (this item is in the parking lot today).
- **P2.3** A quickstart page. The quickstart runs in CI on every change, so it
  cannot silently break.
- **Done when:** on a fresh machine, clone to the first cited answer takes
  **15 minutes or less**, and CI proves it.

### P3. A trust badge you can count on. Comes from research R2

- **P3.1** The badge states a measured accuracy, for example "Supported: right
  about 9 times in 10 on questions like this", using the calibration from R2.
- **P3.2** Below a set confidence, Atlas holds back the answer and says why
  (the router's reason, parked today), instead of answering weakly.
- **P3.3** "This changed in version 2.0" warning when the documents contradict
  what the model would have said from memory (R2's drift signal).
- **Done when:** the release test checks the badge's stated accuracy on
  questions it was not tuned on, and blocks a deploy if the claim stops holding.

### P4. The second connector. Only on demand

Confluence or SharePoint, chosen by what P1 users and the five conversations
(O8) ask for. **Not started until at least two people ask for the same one.**

### What pauses

- **The 90-second video (6.1)** waits until P1 ships. A video of Atlas
  answering *your own* files is a stronger demo than the fixed manual.
- **"Maintenance" (8.3)** is withdrawn: the project is active again.
- **The Gemini balance check (8.1)** still matters and stays on the owner's list.

## 4. The research question (research lead's view)

### What Atlas already shows that is worth studying

1. **Grounded is not correct.** Faithfulness is 0.99 but answers were correct
   only 0.77 of the time (16 questions, November). Every claim was backed by a
   passage, yet a quarter of the conclusions were wrong or incomplete. The
   trust badge measures the first number. Users read it as the second.
2. **Documents newer than the model.** On DuckDB 2.0, a model answering from
   memory gives the *old* behaviour with full confidence (`X'CAFE'` was text,
   now it is binary data). Atlas has a natural testbed where memory and
   documents disagree.
3. **Answer reuse under permissions.** Reusing an answer when the evidence
   matches: 53% of rewordings reused, 0 wrong out of 210, behind document
   permissions.

### What already exists (literature check, 2026-12-18, first pass)

| Our angle | Closest prior work | What is left for us |
|---|---|---|
| Calibrated trust verdicts | [CiteGuard (ICML 2026)](https://proceedings.mlr.press/v306/jiang26f.html) and [conditional conformal factuality](https://arxiv.org/html/2506.20978v1) calibrate sentence-level *faithfulness*; [a robustness study](https://arxiv.org/pdf/2603.16817) finds these guarantees break under distribution shift | Calibrating answer-level **correctness** (not only faithfulness), and testing it across real **version changes** as a natural shift |
| Memory vs documents | [When LLMs Lag Behind](https://arxiv.org/abs/2604.09515), [LibEvoBench](https://arxiv.org/pdf/2606.25402) and [GitChameleon](https://arxiv.org/html/2507.12367v1) cover this for *code generation* | Question answering over manuals, where wrong answers are prose, not failing code; using memory-vs-documents disagreement as a **warning signal** |
| Permission-safe reuse | [Permission-Aware Answer Caching](https://arxiv.org/pdf/2612.11779) (December 2026) addresses close to the same problem | **Low novelty now.** At most a replication on a live system |

This is one day's search, not a review. R0 below does the real review.

### The main question

> **When a RAG system says its answer is supported, how often is it right, and
> does that hold when the documents change version?**

Hypotheses, written before any run (as HyDE's prediction was, 2026-09):

- **H1.** A faithfulness verdict alone predicts correctness poorly on questions
  whose answer **changed** between versions. Grounded-looking answers still
  carry the old behaviour.
- **H2.** A combined score predicts correctness better than any single signal at
  every coverage level. It combines the verdict, agreement between the two
  searches, and **disagreement between the closed-book and document answers**.
  Measured with risk-coverage curves.
- **H3.** A threshold calibrated on one release loses its promised error rate on
  the next release, and a small re-calibration set restores it.

The secondary question (R3) asks whether evidence-keyed reuse stays leak-free
and how it compares with the December 2026 paper. It becomes a short technical
note, not a paper, unless R0 finds a real gap.

**Research track paused, 2026-12-18 (D15).** Two pilots stopped the main study
under its registered rule, and the owner chose not to spend more. The findings are
in [research/note-docs-newer-than-the-model.md](research/note-docs-newer-than-the-model.md).
R3's free note, written 2026-12-22, compares Atlas's answer reuse with two 2026
papers: [research/note-permission-safe-reuse.md](research/note-permission-safe-reuse.md).
The rest of this section is the plan as it stood before the pilots.

**R0's findings, 2026-12-18 (D13, approved).** H2 and R3
are already published by others. R0 therefore recommends three changes:

- **H2 is reframed** to *test* existing signals rather than invent one.
- **R3 becomes a free note.**
- **A ₹15 pilot opens R1.** Atlas must be wrong on 15–35% of its questions, or a
  trust signal has nothing to predict.

Verdict: [research/r0-literature-review.md](research/r0-literature-review.md).
Final hypotheses and tests: [research/r0-analysis-plan.md](research/r0-analysis-plan.md).

## 5. Research milestones

| ID | What | Output | Cost | Done when |
|---|---|---|---|---|
| **R0** | Literature review, about 30 papers; final hypotheses; analysis plan; **go/no-go** on each question | Annotated reading list; a pre-registered plan committed to the repo | ₹0 | The owner reads a 1-page verdict: novel enough or not, and why |
| **R1** | **Drift benchmark:** about 300 questions over DuckDB 2.0 plus two more software releases published after the models' training data. Each question is labelled: behaviour changed or unchanged, unanswerable, single or multi-page, with key facts | A dataset with a datasheet, released under the documents' own licences (DuckDB docs are MIT) | ≈₹100 | The owner hand-checks 60 random items (about 2 hours). The AI judge agrees with the owner on at least 85% of them, with the agreement statistic reported |
| **R2** | **Main study:** H1–H3 across about 6 set-ups (with and without documents, verdict methods, two models) | Risk-coverage curves with 95% confidence intervals, paired tests, every number reproducible from stored reports | ≈₹700, asked run by run | Each hypothesis is confirmed or refuted on held-out questions. A refuted hypothesis is reported, not dropped |
| **R3** | Permission-safe reuse: replicate on the 15-case leak suite and extend it | Short technical note | ≈₹50 | Leak rate and reuse rate with confidence intervals |
| **R4** | Write-up: preprint, open benchmark, code | arXiv preprint; venue chosen after R2 | ₹0 | Submitted, or a written decision not to submit |

**Rigour rules for the research track.**

- Hypotheses and the analysis plan are committed **before** any paid run.
- Questions used to tune anything never score the result.
- Everything uses fixed model versions, recorded settings and stored raw
  outputs, so anyone can recompute every figure.
- Results that go against us are published with the rest.

**Limitations we already know.**

- One human labeller, the owner.
- An AI judge with its own biases.
- Software manuals only, so the results may not hold for HR policies or tickets.
- Three releases is a small number of "shifts".

R0's power analysis: 300 questions detect paired differences of about 7
percentage points, against about 30 points for today's 16 questions (the
analysis plan, section 7, gives the assumptions).

## 6. How the two tracks feed each other

- **Shared code.** Research set-ups are switches in the same codebase. Nothing
  forks.
- **R2 becomes P3.** A finding reaches users only through the release test,
  like every other change.
- **P2 is the research artefact.** The open-source release is what reviewers
  and other researchers run, so it must reproduce R2's numbers.
- **P1 supplies real questions.** With consent and no stored text by default,
  P1 can later give a real-user check of R2. That needs an opt-in screen and a
  privacy note first, so it is **not** part of the first plan.

## 7. Order and timing

One owner and one developer (Claude), so at most one product item and one
research item run at a time. The timing is in working weeks, not dates.

| Weeks | Product | Research |
|---|---|---|
| 1–2 | P2.1 licence and secret scan; P1 design | **R0** review and go/no-go |
| 3–5 | **P1** build and live (one owner deploy) | **R1** benchmark |
| 6–8 | **P2** one-command start, quickstart in CI | **R2** runs (spend asked run by run) |
| 9–10 | **P3** calibrated badge | R2 analysis; **R3** |
| 11–12 | First outside users on P1; the video (6.1) | **R4** write-up |

**Money.** Product build is about ₹0, and P1's live use stays under the existing
site cap. Research is about **₹850 in total**, never spent without the owner's
yes on each run's ₹ figure.

**Owner time.** Five decisions in D12, about 2 hours of labelling in R1, one
deploy per milestone, and P1's first outsider.

**What this plan does not settle.** Whether anyone wants Atlas. P1's numbers are
the first real answer to that, and the plan should be revisited once they are in.
