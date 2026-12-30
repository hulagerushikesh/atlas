# Spec: per-question results tables for the preprint's test-set runs

Requirement: `planning/requirements/2026-12-30-per-question-tables.md` · Written by: business-analyst agent

## Decisions already made (team lead, 2026-12-30; not open)

1. The table is generated. `scripts/r2_tables.py` is committed, and so is its output
   under `eval_data/research/r2/tables/` (small; reviewers read numbers without running code).
2. Step A's report (`eval_data/reports/r2-stepA_20261230-134516.json`) ran with the
   in-memory keyword store, so it is **exploratory**. Future paid test-set reports carry
   the key-fact judge `answer_correct` (`src/atlas/evaluation/metrics/answer_correct.py`)
   and record `keyword_store=` and `fixes=` in `pipeline_config.description` (already in
   the working tree's `scripts/run_eval.py`: `... keyword_store=qdrant fixes=00`). The
   script reads `answer_correct` when present; when absent the A2 label is empty and
   flagged. Nothing is re-judged.
3. A report row's run identity comes from `pipeline_config` (name, description,
   overrides). The step-A report is condition `exploratory: keyword_store=memory`.
4. Local-model answer files add rows with status only (answered / refused / out of
   scope) and empty scores.
5. One dev task (dev-research): `scripts/r2_tables.py` plus tests in `tests/unit/scripts/`.

## What the code actually looks like (read 2026-12-30)

- **Reports** (`eval_data/reports/r2-*.json`): keys `pipeline_config{name,description,overrides}`,
  `sample_results[]`, `dataset_name`, `dataset_fingerprint`, `answers_fingerprint`. No run
  timestamp inside: it is in the file name (`_YYYYMMDD-HHMMSS`). Each sample has
  `sample_id`, `question`, `generated_answer`, `retrieved_chunk_ids`, and
  `metrics[]` of `{metric_name, score, reasoning, applicable}`.
- **The fingerprint is over the subset that ran**, not all 120: `run_eval.py --only-ids`
  subsets the dataset before `dataset_fingerprint` is taken. Verified: the 40 step-A ids of
  `drift_test.json` give `92a87c33d7498e89` (the report's value); all 120 give
  `603ae17f0a4bf622`. The check must recompute it on the report's own ids with
  `atlas.evaluation.dataset.dataset_fingerprint`.
- **Step A's description has no `fixes=` or `keyword_store=`** (it predates them). Its
  fixes setting is "off" per `docs/research/step-a-results.md`. The script needs one
  named, commented exception for this file; every other report without `fixes=` stops.
- **Fixes code**: `run_eval.py` writes `fixes=<answer_supported_part><strict_details>`
  (`00`, `10`, `01`, `11`); `r2_study.py` uses `none`, `1`, `2`, `12`. The table uses the
  `r2_study` names (`00→none, 10→1, 01→2, 11→12`); closed-book rows are `n/a`.
- **Local answer files** (`eval_data/research/r2/`): written by `r2_study.out_path` as
  `<set>__<model>[__fix<N>].jsonl`. Test-set names are `test__…` (retrieval, has a
  `fixes` field per row) and `test-closed__…` (closed-book, no `fixes` field). Today
  only `design__*.jsonl` exist (design set, ids `dp-*`): **they are ignored**, so today
  there are zero local test rows. (The requirement's `*__test*.jsonl` guess is wrong.)
  Rows carry `id, question, model, digest, answer, at` and, for retrieval, `fixes`, `chunk_ids`.
- **Status rules** live in `src/atlas/orchestration/generator.py`:
  `is_out_of_scope_message` → `out_of_scope`, else `is_refusal` → `refused`, else
  `answered` (together these are `is_non_answer`). They import with an empty environment
  (checked: no keys needed).
- **Counts in stored reasoning**:
  - answer_correctness: `"P/T reference facts present, M missing, C contradicted."`
    (35 of step A's 40 rows; out-of-scope rows and the refused answerable row say otherwise).
  - faithfulness: `"Score S over N claims."` + `" Unsupported: [<python list repr>]"` or
    `" All claims supported."`; the list parses with `ast.literal_eval` (3 unsupported
    claims in step A, 0 parse failures).
  - answer_correct: `"All N key facts stated."`, `"Not stated: <fact> (missing|contradicted); …"`,
    `"Out of scope: refused."`, `"Out of scope: answered instead of refusing."`,
    `"Refused a question the documents answer."`; inapplicable when no key facts or the
    judge's verdict list was malformed.
- **A2 label rule** (`docs/research/r0-analysis-plan.md` §Labels): correct = no key fact
  missing or contradicted; incomplete = one missing, none contradicted; memory-driven
  wrong = a key fact contradicted by the old (1.x) behaviour the closed-book run gave.

## Output

`python scripts/r2_tables.py` (no arguments needed) writes two files and prints the summary:

- `eval_data/research/r2/tables/per_question.csv` — one row per question × writer × mode ×
  fixes × condition, sorted by (`id`, `writer`, `mode`, `fixes`, `condition`).
- `eval_data/research/r2/tables/summary.md` — coverage per writer/mode/fixes/condition
  ("40 of 120 covered"), status counts, and the list of columns that are empty because
  their input does not exist yet, with why.

`python scripts/r2_tables.py --check` rebuilds in memory and exits 1 if either committed
file differs (so CI or a reviewer can prove the committed table is current).

Columns, in order:

| Group | Columns |
|---|---|
| Question (from `drift_test.json` metadata) | `id`, `category`, `drift`, `hard_kind`, `multi_page`, `design_fact_overlap`, `human_edited`, `n_key_facts` |
| Run identity | `writer` (model id), `writer_digest` (Ollama digest; empty for Gemini), `mode` (`retrieval` / `closed_book`), `fixes` (`none`/`1`/`2`/`12`/`n/a`), `keyword_store` (`memory`/`qdrant`/empty), `condition` (`exploratory: keyword_store=memory` or `final`), `run_name`, `source_file` (repo-relative), `run_time` (`YYYY-MM-DD HH:MM:SS`) |
| Answer | `status` (`answered` / `refused` / `out_of_scope`) |
| Stored scores | `faithfulness`, `coverage`, `answer_correctness`, `answer_correct`, `context_recall`, `context_precision`, `answer_relevance` |
| Counts from reasoning | `facts_present`, `facts_missing`, `facts_contradicted`, `facts_total` (answer_correctness), `claims_total`, `claims_unsupported` (faithfulness), `key_facts_missing`, `key_facts_contradicted` (answer_correct) |
| A2 | `a2_label` (`correct` / `incomplete` / `memory-driven wrong` / empty), `a2_note` (why empty) |

Formatting for byte-identical output: UTF-8, `\n` line endings, booleans `true`/`false`,
scores written exactly as stored (`repr` of the JSON float), empty string for every
missing or not-applicable value, no build timestamp anywhere.

A2 label from `answer_correct` (never from `answer_correctness`, which is shown under its
own name only):
- score 1.0, answerable row → `correct`;
- score 0.0, every failed key fact `(missing)`, none `(contradicted)`, status answered →
  `incomplete`;
- any `(contradicted)` → empty, note `contradicted: needs closed-book comparison`
  (memory-driven wrong needs the closed-book answer; no rule in this task decides it);
- refused answerable row → empty, note `refused`;
- out-of-scope question (`category = out_of_scope`) → empty, note `not applicable: out of scope`;
- metric absent from the report → empty, note `no answer_correct in this report`;
- metric present but not applicable → empty, note `answer_correct not applicable`;
- local-model rows → empty, note `not scored yet`.
Key-fact counts are found by matching each frozen key fact `f` as `"<f> (missing)"` /
`"<f> (contradicted)"` in the reasoning, not by splitting on `;` (facts can contain `;`).

## Acceptance criteria
- [ ] AC1: `python scripts/r2_tables.py` runs with `env -i PATH=… HOME=…` (no keys, no
  network) in under 10 seconds on today's data and exits 0. A unit test that blocks
  sockets (monkeypatch `socket.socket`) runs the build on fixtures and passes.
- [ ] AC2: Running it twice gives byte-identical files (`shasum` equal); unit test builds
  twice from the same fixtures and compares bytes. `--check` exits 0 right after a build
  and 1 after any byte of `per_question.csv` is changed (unit test).
- [ ] AC3: On today's data `per_question.csv` has exactly **40 data rows**, all
  `writer=gemini-3.1-flash-lite`, `mode=retrieval`, `fixes=none`,
  `condition=exploratory: keyword_store=memory`, `keyword_store=memory`; their ids equal
  the 40 ids in `drift_test_stepA.ids` and none of the other 80. `summary.md` contains
  `40 of 120 covered` for that line. The four `design__*.jsonl` files add no rows and the
  summary lists them as ignored (not test-set files).
- [ ] AC4: Today's statuses are **36 answered, 3 out_of_scope, 1 refused**.
- [ ] AC5: Every question-metadata column equals `drift_test.json` for that id (unit test
  over the real file, no model call).
- [ ] AC6: For each stored metric, the mean of the non-empty column over the 40 rows
  equals `aggregate_scores[metric]` in the report to 4 decimals (context_precision 0.5333,
  context_recall 0.9722, faithfulness 0.9736, answer_relevance 0.8647,
  answer_correctness 0.84, coverage 0.8889). This proves not-applicable scores are empty,
  not 0 (the 4 non-applicable faithfulness/coverage/relevance/precision/recall rows each).
- [ ] AC7: Counts from reasoning: `facts_*` filled on exactly 35 rows; total
  `facts_contradicted` = 1; total `claims_unsupported` = 3; a reasoning string that
  doesn't match the expected pattern leaves the counts empty (unit test), never 0.
- [ ] AC8: `answer_correct` and `a2_label` are empty on all 40 rows today, `a2_note` is
  `no answer_correct in this report`, and `summary.md` lists `answer_correct` and `a2_label`
  as missing for this run. A fixture report that includes `answer_correct` gets the labels
  `correct` / `incomplete` / empty-with-note exactly as the rule table above (one unit test
  per branch, including a key fact containing `;`).
- [ ] AC9: Adding a second fixture report with 80 other ids (description with
  `keyword_store=qdrant fixes=00`) adds 80 rows under `condition=final` with no code
  change; a fixture with the same 40 ids under `qdrant` coexists with the exploratory 40.
- [ ] AC10: Each of these stops the command with exit code 1, a one-line message naming the
  file, and **no output file written or changed** (unit test each):
  a) report fingerprint ≠ `dataset_fingerprint` of `drift_test.json` restricted to the
     report's ids, or `dataset_name ≠ drift_test_v1`;
  b) a report or answer-file id not in the frozen test set, or its question text differs;
  c) the same id × writer × mode × fixes × condition in two files (or twice in one file);
  d) a report whose fixes can't be determined (no `fixes=` in description, not the named
     step-A exception), or overrides that set `generator.answer_supported_part` /
     `generator.strict_details` disagreeing with the description;
  e) a `test__*.jsonl` row with no `fixes` field, or rows in one file with different
     `fixes`, or a `fixes` value that disagrees with the file-name tag;
  f) a local row whose `digest` isn't the pin in `r2_study.WRITERS` for its `model`;
  g) `drift_test.json` not matching `drift_test.sha256` (reuse `r2_study.frozen_ok`).
- [ ] AC11: Local fixtures: a `test__qwen2.5_3b__fix12.jsonl` row and a
  `test-closed__qwen2.5_3b.jsonl` row each produce one row with status set, `mode`
  `retrieval`/`closed_book`, `fixes` `12`/`n/a`, every score column empty, and
  `a2_note=not scored yet`. Summary shows closed-book coverage as "n of 120 (of 60 changed)".
- [ ] AC12: `make lint`, `make typecheck`, `make test-unit` pass locally and in CI.
- [ ] AC13: `git diff --stat` touches only `scripts/r2_tables.py`,
  `tests/unit/scripts/test_r2_tables.py` (+ fixtures under `tests/unit/scripts/fixtures/r2_tables/`
  if used) and the two new files in `eval_data/research/r2/tables/`. `drift_test.json`,
  `drift_test.sha256`, the analysis plan, every `eval_data/reports/*` and every
  `eval_data/research/r2/*.jsonl` are unchanged.

## Edge and failure cases
- Report missing a metric entirely (e.g. no `coverage` in an older run): column empty,
  summary lists it as missing for that run. Not an error.
- `applicable: false` with a non-zero stored score (step A's refusals store
  faithfulness 1.0, not applicable): must be empty, not 1.0.
- Out-of-scope rows' `answer_correctness` reasoning (`Out-of-scope row: …`) is not the
  facts pattern: score kept (it is applicable), `facts_*` empty.
- Answer that starts with the refusal sentence then adds detail (dt-109): `is_refusal`
  says answered, so status `answered`; do not invent a looser rule.
- Faithfulness `Unsupported:` list that fails `ast.literal_eval`: `claims_unsupported`
  empty, `claims_total` still filled; counted in the summary as a parse miss.
- Empty or partial `.jsonl` (a stopped run): rows that exist are used; a trailing blank
  line is skipped; a malformed line stops with the file and line number.
- File-name timestamp missing or malformed on a report: stop (run time can't be determined).
- Report whose `pipeline_config.description` has no `chat=`: stop (writer unknown).
- Report with sample ids not in any registered batch file: allowed (batches are a
  convenience); only membership in the frozen 120 is required.
- `eval_data/research/r2/tables/` doesn't exist yet: created. Files are written via a temp
  file and rename only after all checks pass, so a failed run leaves the old table intact.
- The tables dir sits inside `eval_data/research/r2/`; the jsonl glob must not pick up
  anything under `tables/`.

## Files likely touched
- `scripts/r2_tables.py` — new. Imports `r2_study` (TEST_SET, TEST_HASH, OUT_DIR, WRITERS,
  frozen_ok) the way `tests/unit/scripts/test_r2_study.py` does (`sys.path` insert of
  `scripts/` and `src/`), `atlas.evaluation.dataset` (`EvalDataset`, `dataset_fingerprint`)
  and `atlas.orchestration.generator` (`is_refusal`, `is_out_of_scope_message`). Pure
  functions (parse report → rows, parse jsonl → rows, label, render CSV/summary) kept
  separate from file I/O so tests use small dicts.
- `tests/unit/scripts/test_r2_tables.py` — new; small made-up reports/answer files in
  `tmp_path`, plus read-only tests over the real step-A report and `drift_test.json`.
- `eval_data/research/r2/tables/per_question.csv`, `eval_data/research/r2/tables/summary.md` — new, generated.
- Read only (no edits): `scripts/r2_study.py`, `scripts/run_eval.py`,
  `src/atlas/evaluation/dataset.py`, `src/atlas/orchestration/generator.py`,
  `src/atlas/evaluation/metrics/{answer_correct,answer_correctness,faithfulness}.py`,
  `eval_data/research/drift_test.json`, `eval_data/reports/r2-stepA_20261230-134516.json`.

## Tasks
| # | Role | Task | Files | Can run alongside |
|---|---|---|---|---|
| 1 | dev-research | Build `scripts/r2_tables.py` (build + `--check`) and its unit tests per AC1–AC13; run it on today's data and commit the two generated files | `scripts/r2_tables.py`, `tests/unit/scripts/test_r2_tables.py`, `eval_data/research/r2/tables/*` | Yes: touches nothing the team lead's in-flight `run_eval.py` / `test_r2_study.py` edits touch |

## Risks
- Answer path touched (release check ₹15 before deploy): **no** — new script and tests only;
  it imports `atlas.orchestration.generator` and `atlas.evaluation.dataset` read-only and
  changes nothing under `src/`, `data/index` or `config.py`.
- Spend: **none** (no model call; nothing re-judged).
- Heavy laptop run: **none** (reads JSON, seconds, no Ollama).
- Coupling: the script depends on the exact reasoning strings above. If a metric's
  wording changes, counts go empty (never wrong) and the summary shows parse misses.
- The step-A exception is hard-coded by file name; it must say why in a comment and
  apply to that one file only.

## Open questions
- (Team lead, not blocking today) When `r2_study.py local --set test` exists, its rows
  should record which report supplied the passages (and so its keyword store). Until then
  local retrieval rows get `keyword_store` empty and `condition=final`; a local run on
  step A's exploratory passages would be mislabelled. Suggest adding a `passages_from`
  field to those rows when that subcommand is written.
- (Owner, not blocking this task) The A2 rule for "memory-driven wrong" needs the
  contradicted fact compared with the closed-book answer; no committed procedure decides
  that yet, so those rows stay empty with a note. It must be settled before the H4 analysis.
