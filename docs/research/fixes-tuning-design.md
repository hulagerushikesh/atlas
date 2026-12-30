# Fixes 1 and 2: first tuning pass on the design set (2026-12-30)

Exploratory. Design set only (`drift_pilot.json` + `drift_repilot.json`, 80 questions,
77 with passages); the frozen test set was not touched. Writer `qwen2.5:3b`
(digest `357c53fb659c`), same passages the live pipeline retrieved in the R1 pilots,
local Ollama, ₹0. Both switches on (`--fixes 12`) against both off.

Counted by script, on the 77 answers that had passages:

| | Fixes off | Fixes on |
|---|---|---|
| Plain refusal | 11 | 6 |
| Copies the prompt's example release (`0.104.0`) | 18 | **0** |
| Has a version or date that no passage states | 19 | **0** |
| No citation marker at all | 47 | 34 |
| Degenerate answer (under 40 characters, not a refusal) | 2 | 6 |
| Median length (characters) | 248 | 270 |

Read by hand:

- The 6 remaining refusals are all on questions the documents do not answer
  (pg_cron-style scheduling, row-level security, multi-writer cluster, GPU,
  end-of-life date, upsert returning changed rows). Fix 1 did not make Qwen answer
  those.
- Of the 5 refusals fix 1 turned into answers, 2 are good (a false premise about
  `ON CONFLICT` corrected with `MERGE INTO`; a removed `enable_peg_parser()`
  correctly called removed), 1 is wrong (an invented placeholder for empty
  structs), and 2 are degenerate (`[N] [1] [3]`, `[DIGITS]`): the 3B model echoed
  the citation rule instead of answering.

What this does and does not show: fix 2 removes the leaked example date and
every unsupported version or date in this run, on one small writer. Fix 1
recovers some partial answers but also produces new junk on a 3B model. None of
this is a test of H6: that is paid steps C and D on the frozen test set, judged by
the registered metrics. Prompt wording may still change on the design set before
step C; after it, the fixes are frozen.
