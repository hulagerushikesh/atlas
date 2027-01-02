# What happened on Atlas, 18 Dec 2026 – 2 Jan 2027

*Written 2 Jan 2027 for you (the owner), before you open Atlas again. Plain words; about 10 minutes to read. Links go to the files in this repository.*

## The short version

We did two things in parallel: made Atlas easier for strangers to try (the **product track**), and ran a small study for an arXiv paper (the **research track**). The study did not find what we expected. We are publishing it anyway, honestly, as a "what we expected did not hold, and here is what we saw instead" paper. You submit it on **Thu 7 Jan**.

Research spend for the paper's study: about **₹110** in Gemini calls, every step approved by you first. The live site was last updated on 22 Dec, when self-serve was switched on. Nothing from the research has been deployed.

## 1. The product track (18–22 Dec, plus one fix on 31 Dec)

- **Self-serve sign-up (P1).** A stranger can now sign in, upload their own files into a private "personal sheet", and ask questions, within a small spending allowance (₹2 a day per person, ₹5 a day for all strangers together). They get three suggested questions from their own files. Personal sheets are cleaned up after 30 days, and a "delete all" button removes everything. A fresh-account test reached a cited answer **1 min 52 s** after sign-up. It is switched on, limited to 20 sheets.
- **Quickstart (P2).** A developer can clone the public repo and get a cited answer with one script, proven in **209 s** on a fresh copy. The code is Apache-2.0 licensed.
- **31 Dec:** an emptied personal sheet now frees its place, and the server half of a "this answer may be incomplete" note was built. Neither is deployed yet: any deploy first needs a ₹15 release check, which I will ask you about separately.
- **Parked:** P3 (trust badges that state a measured accuracy, and a "this changed in a newer version" warning). It waits on what the research shows.

## 2. The research question

Atlas answers questions from documents and shows sources. Many such systems also show a **trust score**. The usual one is **faithfulness**: does every sentence in the answer appear in the retrieved passages?

Our worry: an answer can be **faithful but incomplete**. It says only true things from the documents but leaves out the part you needed. Faithfulness cannot see that. We built a second check, **coverage**: what did the question ask for, and did the answer give it?

We tested this where it matters most: documents **newer than the model**. We used the **DuckDB 2.0 manual**, released after the AI models were trained, so the model's memory holds the *old* DuckDB behaviour and the documents hold the *new* one.

## 3. What we did, step by step

1. **Pilots (18 Dec).** 80 trial questions. Gemini (the model Atlas uses) was rarely wrong, and when it was, it left things out while still scoring 100% on faithfulness. That gave us the idea.
2. **Fixed the rules before the data (24 Dec).** We wrote down three predictions and how we would test them, and saved that publicly in git *before* collecting new answers. This is called pre-registration. It stops anyone, us included, from moving the goalposts after seeing results.
   - **H4:** models differ in how often old memory beats the new documents.
   - **H5:** coverage tells right from wrong answers better than faithfulness.
   - **H6:** two prompt changes ("fixes") cut incomplete answers without adding made-up details.
3. **120 new test questions (25 Dec).** Claude drafted them from the DuckDB changelog. You checked a random 30 and found no problems. The file was then locked: a test fails if anyone edits it.
4. **Three writers answered them (30–31 Dec).** Gemini (the live one), plus two small free models run on your laptop: **Qwen** and **Llama**, both about 3 billion parameters. All three got *exactly the same passages*, so only the model differed. Each also answered without any documents ("closed-book") to see what it remembers.
5. **Grading.** A Gemini "judge" marked each answer correct, incomplete or wrong, and scored faithfulness and coverage.
6. **Fixes tested (31 Dec).** Gemini re-answered all 120 with both fixes on.

## 4. What we found

**None of the three predictions held.** That is a real result, and the paper reports it first.

- **H4, memory beating documents:** rare for every model. Gemini 1 and Qwen 5 of 97 changed questions. The difference could be chance.
- **H5, coverage vs faithfulness, all models together:** coverage was **not** better; faithfulness was slightly ahead.
- **H6, the fixes:** did not reduce incomplete answers (6 went to 8). Worse, they made Gemini answer two questions it had rightly refused.

**What we saw instead (a hint, not proof):**

- **Gemini's** 9 wrong answers all got a perfect faithfulness score. Faithfulness was blind to them; coverage did a bit better.
- The **small models'** wrong answers usually contained made-up details, so faithfulness *did* catch them.
- So **which trust score works may depend on which model writes the answer.** But the Gemini side rests on only 9 errors, and changing the verdict on one answer erases it. The paper now says exactly that.

## 5. Checks on our own work (1–2 Jan)

- **Your 20-label check:** you agreed with all 20 of Claude's labels, so those labels stand.
- **The 60 hand labels:** you chose to skip them. The paper says no person checked the judge.
- **Second judge instead:** Claude re-graded 60 answers blind. It agreed with the Gemini judge on **53 of 60**. All 7 disagreements were Gemini passing answers Claude failed, so the Gemini judge **may be too lenient**. The paper says this.
- **Reviewer-2 pass:** an independent AI reviewer attacked the draft. It found **no wrong numbers**, but the headline was too confident. We softened the title to "*may* depend on the writer" and added six weaknesses we had not admitted (for example, Gemini already knew part of DuckDB 2.0 from memory).

## 6. What the paper can and cannot claim

- **Can:** a careful, pre-registered, fully reproducible test; honest nulls; a free benchmark built from a real software release.
- **Cannot:** that coverage is better, that faithfulness is useless, or that anything here holds for other documents or bigger models. One manual, three models, and a judge from the same family as the main model.

## 7. What is left, and what I need from you

| When | What | Who |
|---|---|---|
| Today / 6 Jan | Read the paper ([main.pdf](paper/main.pdf), 9 pages, about 30 min) and this note; send me your review | You |
| 6 Jan | Check the "Use of AI" section: it is written as your statement, in first person | You |
| 7 Jan | Re-run every number, check references, tag the release | Claude |
| 7 Jan | **Submit to arXiv** from your account (before 14:00 US Eastern, 00:30 IST on 8 Jan) | You |
| 12 Jan | LinkedIn post and one figure (I draft, you post) | Both |

**Still open from before:** check whether arXiv asks you for an endorsement (it sometimes does for first-time submitters in cs.CL). If it does, tell me early.

## Where things are

- The paper: [paper/main.tex](paper/main.tex) (source) and [paper/main.pdf](paper/main.pdf) (to read)
- Results in one page: [a2-results.md](a2-results.md)
- The rules we fixed in advance: [r0-analysis-plan.md](r0-analysis-plan.md)
- Day-by-day plan: [plan-preprint-jan-2027.md](plan-preprint-jan-2027.md)
