# Literature update for the January preprint (2026-12-24)

*Day 1 of [plan-preprint-jan-2027.md](plan-preprint-jan-2027.md). Adds to the
47-paper [R0 review](r0-literature-review.md) of 2026-12-18. Six web searches; the
five closest papers' arXiv abstract pages were read on 2026-12-24. **Abstracts only**:
no full text or code was read, so every claim below is the abstract's own. Written
before amendment A2, and used to shape it.*

## 1. Verdicts

| Plan item | What 2026 already has | Verdict |
|---|---|---|
| **"Asks / gives" coverage check** (H5) | **Q-CARE** (Choi et al., [2608.11238](https://arxiv.org/abs/2608.11238), COLM 2026) splits a query into sub-queries and scores *Completeness* as the share an answer addresses; it correlates better with people than RAGChecker and RAGEval. TREC RAG 2026 nugget coverage does the same with reference nuggets ([2611.16425](https://arxiv.org/abs/2611.16425)) | **Not new as a measure.** Ours is a replication of the idea with a different prompt. What the abstract does not test, and H5 does: whether coverage predicts *correctness* better than a *faithfulness* score, under real version change. The paper must say "replicates Q-CARE-style completeness" and claim only the comparison |
| **Memory errors vs model size** (H4) | **Prior Dominance** (Or, [2606.23695](https://arxiv.org/abs/2606.23695)): from 1.5B to 72B, small models follow the evidence as well as or better than large ones; prior dominance grows with scale. Earlier work points the same way (larger models resist contradicting context). But **Mohammadi** ([2611.33428](https://arxiv.org/abs/2611.33428)) finds qwen2.5:7b fills 46% of uncovered question parts from memory where gemini-3.5-flash-lite fills 0 of 786 | **The direction is contested.** H4 as drafted ("smaller is worse") has published evidence against it. A2 makes H4 **two-sided**: the writers differ, direction not assumed. Either result is publishable, and our 4 writers differ in family as well as size, so no scaling claim is made |
| **Fix 1: answer the supported part** (H6) | **Mohammadi** ([2611.33428](https://arxiv.org/abs/2611.33428), v2 17 Dec 2026): part-level scoring of three-part questions, 120 cases, six models; a two-sentence "answer only from the material" instruction cuts gap-filling to 0.09 or below. Partial abstention is a named idea ([2611.35741](https://arxiv.org/abs/2611.35741)); over-refusal in RAG is measured ([2509.01476](https://arxiv.org/abs/2509.01476), [2612.28091](https://arxiv.org/abs/2612.28091)) | **Closest prior work; must be cited and compared.** It uses synthetic material and asks whether models *fill gaps*. Ours uses a real manual under version change and asks whether a fix *recovers the supported part without adding unsupported claims*. Its part-level scoring is a good model for our labels |
| **Fix 2: strip unsupported side details** | Mohammadi separates "an added unsupported claim on covered parts" from gap-filling, the same split as our invented release dates | Same measurement idea. Our contribution is the real-release setting and the claim-check catch rate (5 of 6 in the pilot) |
| **The setting: documents newer than the model** | Knowledge-conflict methods keep coming (CARE, [2612.01132](https://arxiv.org/abs/2612.01132), NeurIPS 2026; ReCon, [2611.35803](https://arxiv.org/abs/2611.35803); conflict-aware RAG, [2611.41367](https://arxiv.org/abs/2611.41367)). Temporal conflict is studied on Wikidata facts (Right Knowledge, Wrong Answer, [2606.20959](https://arxiv.org/abs/2606.20959): the newer fact is often known but not preferred). Version benchmarks are about **code** (GitChameleon 2.0, VersiBCB) | **Still open, as R0 found.** No paper found asks questions about a manual released after the model, with the release's real changelog as ground truth, and compares trust signals there |

## 2. What changes in the plan

1. **H4 becomes two-sided** (A2). The paper reports the per-writer rates and does
   not call it a size effect.
2. **H5 is framed as a comparison**, not a new check: "coverage vs faithfulness as a
   correctness signal under version change". Q-CARE is the named source of the idea.
3. **Related work gains a "partial coverage" paragraph** led by Mohammadi; our labels
   follow its part-level idea (each key fact scored present / missing / contradicted).
4. **Pilot overlap to note in the paper:** Mohammadi's gemini-3.5-flash-lite result
   (no gap-filling under instruction) matches our pilot's 0 of 49 memory-driven
   wrong answers. Two independent setups agreeing is worth one sentence.

## 3. Limits of this update

- Abstracts only; Q-CARE's prompt may be closer to ours than its abstract shows. The
  full text is read before the related-work section is written (day 9).
- Two arXiv pages show a submission date earlier than their ID's month (2608.11238
  and 2606.23695). The pages were reported as read; dates are cited as the pages give
  them.
- Searches were in English, on the open web, on one day.
