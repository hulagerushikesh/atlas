# Requirement: the build track's next milestone (to about 14 Jan 2027)

Date: 2026-12-31 · Asked by: owner · Written by: product-owner agent

**Goal (one sentence):** Move the product forward beside the preprint: get the first real
outsider through "bring your own documents" (P1), and turn the research's clearest finding
into something a user sees: a note when an answer leaves part of the question unanswered.

**Who it is for:** a stranger trying Atlas on their own files, and the owner, who needs to
know whether anyone wants it (`docs/product-and-research.md` §7, last paragraph).

**Where the product stands (checked, not assumed):**
- P1 went live on 22 Dec with 20 places; the only test was the owner's own fresh account,
  1 min 52 s to a cited answer. "One real outsider still to come" (`planning/PLAN.md`, T56).
- P1.1–P1.4 are built (steps B1–B5, T56 and log 19–22 Dec) but their boxes are unticked;
  "Last updated 2026-12-18" and section 2 (live version, test count) are older still.
- Fixes 1 and 2 are merged but switched off (`src/atlas/config.py`, `GeneratorConfig`); their
  deploy belongs to the research track (`docs/research/plan-preprint-jan-2027.md`, Mon 4 Jan).
- Finding: on Gemini's 9 wrong answers, faithfulness scored all 9 as fully supported (AUROC
  0.48); coverage ranked better (0.69). Exploratory, 108 questions (`docs/research/step-a-results.md`).
  Coverage exists only as a test measure (`src/atlas/evaluation/metrics/coverage.py`),
  not in the live answer.

**Candidate items, ranked:**

| # | Item | Why now | Done means (one testable sentence) | ₹ | Answer path? | Owner acts? |
|---|---|---|---|---|---|---|
| 1 | **First real outsider on P1** | P1's own "done when" is unmet; nothing else says whether anyone wants Atlas | One person the owner did not brief signs up, uploads their own file and gets a cited answer, and the owner's overview shows their sign-up and time to first answer | ₹0 to build; paise live, inside the ₹2/day allowance | No | **Yes:** pick and invite one person; Claude writes the message and reads the numbers |
| 2 | **"May be incomplete" note beside the trust verdict** (coverage signal, behind a switch, off) | Turns the finding into product; faithfulness alone misses the strong model's wrong answers | With the switch on, a test answer that skips part of the question shows which part was not answered, and with it off the answer and cost are unchanged (tests with a stand-in model) | ₹0 to build; one extra short model call per answer when on, cost to be measured first | **Yes** (orchestration, query route, config) → ₹15 release check | Yes: approve the ₹15 check and deploy; turning it on live is a later decision |
| 3 | **Tidy the plan's status** | The plan is "the only current planning file" yet says P1 is not built | P1.1–P1.4, section 2 and the "last updated" line match the log, each tick pointing to its log line | ₹0 | No | No |
| 4 | **"Documents newer than the model" warning (P3.3): design note only** | Asked for, but evidence is thin: 1 of Gemini's 3 wrong-fact answers matched an old answer (log, 30 Dec) | A one-page note states what the warning would say, its extra model call, and the result it waits for | ₹0 | No (note only) | No |

**Recommendation:** run **1 and 2 in parallel**; they share no files (item 1 is an invitation
and reading the overview; item 2 is the answer code and the answer pane). The team lead does
item 3 in one short PR first. Item 2 needs two dev agents (answer pipeline, then console);
with a research dev agent busy, the two-agent laptop limit (`planning/agent-team.md` §3)
means they run one after the other. If item 2 is ready by 4 Jan it can ride the fixes'
release check, one ₹15 instead of two; otherwise it gets its own later.

**Out of scope:** the "emptied sheet still holds a place" fix (another agent); deploying
fixes 1–2 (research track); a stated accuracy on the badge (P3.1, no calibration exists);
P4 second connector (no one has asked); the video (O2); any Gemini run (asked separately);
editing the research's coverage module (product code imports it, never changes it); the
frozen test set (tuning uses the design set only).

**Money:** ₹0 to build · ₹15 release check if item 2 ships on its own · **Laptop load:**
normal tests only, no Ollama · **Live site:** not affected until the owner deploys; item 2
ships switched off.

**Questions only the owner can answer:**
1. Who will be the first outsider, and by roughly when can you invite them?
2. Should item 2 wait for the 4 Jan release check (saves ₹15) or go on its own?
3. Once measured, should visitors see the "may be incomplete" note, or only signed-in users?
