# R0: literature review and go/no-go

Written 2026-12-18 for task T55 (milestone R0). The first page is the owner's verdict.
The rest is the reading list the verdict rests on. The pre-registered analysis plan is
in [r0-analysis-plan.md](r0-analysis-plan.md).

---

## The verdict (one page)

**Main question: GO, but narrower than the draft.** Two of the three ideas in the
draft plan have already been published by others in 2026. What is left is smaller
and still worth doing.

| Draft idea | What we found | Verdict |
|---|---|---|
| **H1.** On questions whose answer changed between versions, a "supported" verdict often comes with a wrong answer | Known in general: an answer can be grounded and still wrong ([GroUSE](https://arxiv.org/abs/2409.06595), [RAGChecker](https://arxiv.org/abs/2408.08067)). Models resist documents that contradict their memory ([ClashEval](https://arxiv.org/abs/2404.10198), [Xie et al.](https://arxiv.org/abs/2305.13300)). But almost every test uses **made-up** conflicts (swapped names, injected falsehoods) or Wikipedia | **Go.** Our version: real conflicts from real software releases, asked as questions about a manual (not as code) |
| **H2.** A new combined score, using "memory answer disagrees with the documents" as a warning | **Already done.** [SABER](https://arxiv.org/abs/2605.18792) (May 2026) combines memory and document answers to decide when to abstain. [Influence Is Not Support](https://arxiv.org/abs/2612.12552) (8 Dec 2026, also pre-registered) verifies only the answers that disagree with memory | **Reframe.** We do not invent a score. We **test** existing signals, these included, on real version changes |
| **H3.** A trust threshold set on one release stops holding on the next | Known for artificial shifts: conformal guarantees break under distribution shift and distractor passages ([Chen et al., March 2026](https://arxiv.org/abs/2603.16817)). **Not tested on natural, release-to-release change** | **Go. This is the most original part** |
| **R3.** Reusing answers safely across people with different permissions | **Already done twice.** [GroundedCache](https://arxiv.org/abs/2605.27494) (May 2026) gates reuse on evidence overlap and support, close to Atlas's design. [Permission-Aware Answer Caching](https://arxiv.org/abs/2612.11779) (Nov 2026) re-checks the reader's access against the answer's sources | **No-go as research.** At most a free blog-style note: "the same idea, built and tested in Atlas: 0 wrong of 210 reuses (switched off live)" |

**The narrowed question:** *Do the trust signals RAG systems use still hold when the
documents move to a new software version? And how much fresh labelled data does it
take to make them hold again?*

**What we would contribute:**

1. A **refreshable benchmark** built from real software releases published after the
   models' training. Each question is labelled "behaviour changed" or "unchanged". The
   closest existing work covers code generation ([LibEvoBench](https://arxiv.org/abs/2606.25402),
   [When LLMs Lag Behind](https://arxiv.org/abs/2604.09515)), retrieval only
   ([Still Fresh?](https://arxiv.org/abs/2603.04532)) or Wikipedia and news
   ([EvoWiki](https://arxiv.org/abs/2412.13582)).
2. A **head-to-head test of existing trust signals** under that change: Atlas's
   claim-by-claim check, a small entailment model, the memory-disagreement signal and
   retrieval scores.
3. **Calibration across releases.** Does a promised error rate survive the next
   version, and how many new labels restore it?

**Honest size.** This is an evaluation-and-benchmark contribution, not a new method. It
suits a workshop or a datasets-and-benchmarks track, not a main-conference methods
paper. If R2 finds nothing interesting, the benchmark and the open code still stand
on their own.

**One new risk the review exposed.** Atlas answered **40 of 40** release-test
questions correctly. A trust signal can only be judged where answers are sometimes
wrong. R1 must therefore aim for questions Atlas gets wrong **15–35% of the time**,
using changed-behaviour, multi-page and unanswerable questions, plus a cheaper model
setting. If a 40-question pilot cannot reach that, we stop before the large spend.

**What changes in the plan (decision D13 for the owner):**

- R2 is narrowed as above.
- R3 is replaced by a free note, saving ≈₹50.
- A ₹15 pilot is added at the start of R1 as a stop point.

The total research ceiling stays **≈₹850**.

---

## Reading list (47 papers; all 46 arXiv ids checked against arXiv on 2026-12-18)

Grouped by what each tells us. One line each: what it does → what it means for Atlas.

### A. Grounded is not correct (RAG evaluation)

- [RAGAS](https://arxiv.org/abs/2309.15217) (2023): reference-free faithfulness and relevance → our faithfulness metric's ancestor; it scores support, not truth.
- [ARES](https://arxiv.org/abs/2311.09476) (2023): trained judges with confidence intervals from a small human set → the model for R1's 60-item human check.
- [RAGChecker](https://arxiv.org/abs/2408.08067) (2024): claim-level diagnosis of retriever and generator → separates our "grounded" and "correct" numbers.
- [GroUSE](https://arxiv.org/abs/2409.06595) (2024): tests the evaluators themselves; LLM judges miss failure modes → our judge must be audited, not trusted.
- [ALCE](https://arxiv.org/abs/2305.14627) (2023): citation quality benchmark → the standard for "each sentence cites its passage".
- [AIS](https://arxiv.org/abs/2112.12870) (2021): defines "attributable to identified sources" → the formal meaning of our Supported badge.
- [FActScore](https://arxiv.org/abs/2305.14251) (2023): atomic-fact precision → our claim-by-claim check follows it.
- [Lost in the Middle](https://arxiv.org/abs/2307.03172) (2023): position effects in long contexts → our 15-passage window; a confound to record.

### B. Memory versus documents (knowledge conflict)

- [Longpre et al.](https://arxiv.org/abs/2109.05052) (2021): entity-swap conflicts; models over-rely on memory → the first conflict benchmark; synthetic.
- [Xie et al., "Adaptive Chameleon or Stubborn Sloth"](https://arxiv.org/abs/2305.13300) (2023): models accept coherent counter-evidence but cling to strong priors → predicts H1.
- [Xu et al., survey](https://arxiv.org/abs/2403.08319) (2024): context-memory, inter-context and intra-memory conflict → our case is context-memory, real-world.
- [ClashEval](https://arxiv.org/abs/2404.10198) (2024): measures how often retrieved content overrides a prior, by the prior's confidence → the method for our closed-book probe.
- [WikiContradict](https://arxiv.org/abs/2406.13805) (2024): 253 real conflicts, Wikipedia → real but not versioned; our neighbour.
- [Task Matters](https://arxiv.org/abs/2506.06485) (2025): conflict harms knowledge-heavy tasks most → manual questions are knowledge-heavy.
- [Does RAG Know When Retrieval Is Wrong?](https://arxiv.org/abs/2605.14473) (2026): elicits context and prior answers separately → a design we can reuse for the memory signal.
- [SABER, "Trust or Abstain?"](https://arxiv.org/abs/2605.18792) (2026): memory-path and document-path reliability, abstention, risk-coverage → **closest to the draft's H2**; a baseline to run.
- [Influence Is Not Support](https://arxiv.org/abs/2612.12552) (2026): disagreement with closed-book triggers verification; pre-registered → **closest in method and rigour**; we follow its reporting style.

### C. Knowledge that changes over time

- [FreshLLMs / FreshQA](https://arxiv.org/abs/2310.03214) (2023): questions whose answers change → news-style; not versioned software.
- [EvoWiki](https://arxiv.org/abs/2412.13582) (2024): auto-updating benchmark of evolved knowledge → the "refreshable" idea, on Wikipedia.
- [RAG or Learning?](https://arxiv.org/abs/2604.05096) (2026): real-world drift of events; vanilla RAG struggles → events, not documentation.
- [Still Fresh?](https://arxiv.org/abs/2603.04532) (2026): drift in a technical-docs retrieval benchmark → retrieval only, no answer trust.
- [When LLMs Lag Behind](https://arxiv.org/abs/2604.09515) (2026): 270 updated APIs; old patterns persist even with docs → code generation; H1's code twin.
- [LibEvoBench](https://arxiv.org/abs/2606.25402) (2026): version-stratified API knowledge; docs help more than naming the version → code twin.
- [GitChameleon 2.0](https://arxiv.org/abs/2507.12367) (2025): version-conditioned code generation → code twin.

### D. Knowing when not to answer (selective prediction and calibration)

- [Geifman and El-Yaniv](https://arxiv.org/abs/1705.08500) (2017): selective classification, risk-coverage → our main plot.
- [Kadavath et al.](https://arxiv.org/abs/2207.05221) (2022): models partly know what they know → self-confidence as a baseline signal.
- [SelfCheckGPT](https://arxiv.org/abs/2303.08896) (2023): consistency across samples flags hallucination → a cheap baseline.
- [Self-RAG](https://arxiv.org/abs/2310.11511) (2023): the model critiques its own retrieval and support → close to Atlas's checking loop.
- [Corrective RAG](https://arxiv.org/abs/2401.15884) (2024): grades retrieval and corrects → close to Atlas's grader.
- [SURE-RAG](https://arxiv.org/abs/2605.03534) (2026): evidence sufficiency as a set; strict conformal targets collapse coverage → warns that our calibrated badge may abstain too much.
- [Counterfactual risk minimisation for RAG](https://arxiv.org/abs/2605.01302) (2026): plain cross-encoders are confidently wrong → retrieval score as a weak baseline.
- [Chain-of-Self-Questioning](https://arxiv.org/abs/2609.17516) (2026): read accuracy and coverage together → reporting rule.
- [Judge, Retrieve, or Abstain](https://arxiv.org/abs/2608.17994) (2026): risk-controlled judging with Clopper-Pearson bounds → the bound we use for H3.

### E. Statistical guarantees (conformal methods)

- [Learn then Test](https://arxiv.org/abs/2110.01052) (2021) and [Conformal Risk Control](https://arxiv.org/abs/2208.02814) (2022): finite-sample risk guarantees → the machinery for "right 9 times in 10".
- [Conformal Factuality](https://arxiv.org/abs/2402.10978) (2024): filter claims to guarantee factuality → the original idea.
- [Conformal-RAG](https://arxiv.org/abs/2506.20978) (2025): group-conditional guarantees for RAG sub-claims → per-group (changed/unchanged) calibration.
- [Principled Context Engineering](https://arxiv.org/abs/2511.17908) (2025): conformal filtering before generation → an alternative place to calibrate.
- [Semantic Illusion](https://arxiv.org/abs/2512.15068) (2025): embedding detectors fail in the tail; entailment does better → include an entailment verifier.
- [Is Conformal Factuality Robust?](https://arxiv.org/abs/2603.16817) (2026): fails under shift and distractors; entailment verifiers match LLM scorers at 1/100 the compute → **H3's starting point**.
- [Factual Confidence Prediction](https://arxiv.org/abs/2605.05244) (2026): exchangeability depends on the retriever → a condition H3 must check.
- [CiteGuard](https://proceedings.mlr.press/v306/jiang26f.html) (ICML 2026): sentence-level false-discovery control → sentence-level alternative to our answer-level verdict.

### F. Judges and their agreement with people

- [Judge's Verdict](https://arxiv.org/abs/2510.09738) (2025): high correlation can hide a judge that is systematically harsh or lenient → report bias, not only agreement.
- [LLM-as-a-Judge for legal RAG](https://arxiv.org/abs/2509.12382) (2025): kappa misleads under skewed labels; prefer Gwet's AC2 → our agreement statistic.

### G. Answer reuse and caches (for the R3 note)

- [GroundedCache](https://arxiv.org/abs/2605.27494) (2026): evidence-validated reuse; wrong cached answers 51.5% → 1.5% under drift → **Atlas's E2.5 idea, published**.
- [Permission-Aware Answer Caching](https://arxiv.org/abs/2612.11779) (2026): provenance re-checked against the reader's live access → **Atlas's permission rule, published**.
- [Key Collision Attack](https://arxiv.org/abs/2601.23088) (2026): semantic caches can be hijacked → a threat Atlas's evidence key may resist; untested.

### Limits of this review

- **Done in one session.** Abstracts were read for the 11 closest papers. The rest
  are placed from their titles and search summaries, and none was read in full.
- **Search found 2026 preprints quickly but may miss** peer-reviewed venues without
  arXiv copies. Before R4 we repeat the search, because this area moves monthly.
- **No paper was found doing exactly the narrowed question.** Absence of evidence after
  about twelve targeted searches is not proof of novelty.
