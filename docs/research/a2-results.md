# A2 results: the three registered tests (31 Dec 2026)

Every number below is rebuilt by `python scripts/r2_analysis.py` from the per-question
table and the committed closed-book labels; the full output is
[analysis.md](../../eval_data/research/r2/tables/analysis.md). Cost ₹0. Pooled
writers: Gemini (live), Qwen 2.5 3B and Llama 3.2 3B, all with the same passages.

## Verdicts

| Test | Registered claim | Result | Verdict |
|---|---|---|---|
| H4 | Memory-driven wrong answers differ across writers | Gemini 1 of 97 (1.0%), Qwen 5 of 97 (5.2%); permutation p = 0.21. Llama 5 of 97 is reported but not tested: only 24 of 97 closed-book answers were old, just under the 25% rule | **Not confirmed** |
| H5 | Coverage predicts *correct* better than faithfulness, pooled | AUROC 0.682 vs 0.760; difference −0.078 (−0.177 to +0.015) | **Not confirmed**; the pooled point estimate favours faithfulness |
| H6 | Fixes cut incomplete answers without more unsupported claims | Incomplete 6 → 8 (p = 0.94); unsupported 4 → 1 (upper bound +0.8) | **Not confirmed** (first half fails) |

## What the data does show (secondary, stated as such)

- **The writer decides which signal works.** For Gemini alone, coverage beats
  faithfulness: AUROC 0.693 vs 0.479, difference +0.214 (+0.047 to +0.393). Faithfulness
  gave all 9 of Gemini's wrong answers a perfect 1.0. For Qwen and Llama it is the
  other way round (difference −0.099 and −0.092, both intervals crossing 0). Small
  writers make visibly unsupported claims (RQ3: 55 of 97 and 62 of 112 answers, vs
  4 of 110 for Gemini), so a claim checker catches them; a strong writer's errors are
  omissions and wrong picks that a claim checker cannot see.
- **Retrieval mostly overrides memory.** From memory, Gemini and Qwen gave the pre-2.0
  behaviour on 42 and 40 of 97 changed questions; with documents only
  1 and 5 of those answers stayed old. Llama, from memory, was unsure on 24.
- **Memory still leaks for small writers.** Of the judged contradictions, 7 of 16
  (Qwen) and 8 of 15 (Llama) repeat old behaviour; Gemini's single case is dt-030
  (`ORDER BY true`).
- **dt-061 is a judge mistake for every writer.** All three labelling passes found the
  answer states the key fact. Counting the 5 "not wrong" rows as correct leaves H5
  unchanged (−0.088, −0.182 to +0.001).

## Proposed reframing (for the owner to agree)

The registered title promised "faithful but incomplete" as a general finding. The
data supports a narrower and, we think, more useful claim:

> *Which trust signal works depends on the writer.* Under version change, a strong
> model's mistakes are faithful omissions that a faithfulness score rates perfect,
> and an asks/gives coverage check sees them; small models' mistakes are unsupported
> claims, which faithfulness catches better. A single badge tuned on one kind of
> writer misleads on the other.

Working title: *Faithful but Incomplete? Trust Signals for RAG Depend on the Writer
When the Documents Are Newer Than the Model.* All three registered tests are reported
as not confirmed, first, with intervals; the per-writer split is labelled secondary.

## Limits that go beside these results

- Closed-book labels are Claude's (one pass per writer), not a person's; the owner
  checked 20 on 2027-01-01 and agreed with all 20, so no second pass is needed
  ([closed-book-label-check.md](closed-book-label-check.md)); 0 of 20 still allows a
  disagreement rate up to 16% (95% Wilson). Llama's
  eligibility sits one label from the 25% line.
- The owner's 60-label check of the judge was skipped (2027-01-01, D-0228); every
  verdict above uses the judge alone, and the paper states this as a departure from
  the registration. Claude, as a blind second judge on the same 60 (addendum
  2027-01-02), agreed on correct versus not correct for 53 of 60 (88%; kappa 0.63,
  AC1 0.83); all 7 disagreements are answers the Gemini judge passed and Claude did
  not (sign test p = 0.016), so the judge may be lenient. Details:
  [judge_agreement_claude.md](../../eval_data/research/r2/tables/judge_agreement_claude.md).
- Gemini has only 9 wrong answers, so its per-writer interval is wide.
- One manual (DuckDB 2.0); questions written with AI help; Gemma left unjudged.
