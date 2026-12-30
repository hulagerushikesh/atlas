# Requirement: per-question results tables for the preprint's test-set runs

Date: 2026-12-30 · Asked by: owner · Written by: product-owner agent

**Goal (one sentence):** One free, offline command turns every stored test-set run (Gemini reports now; fixes on/off, closed-book and local-model runs as they arrive) into one per-question table: one row per question × writer × condition, with the frozen question's labels beside that run's raw answer status and scores. H4–H6 and RQ3 then read this table and never the raw files.

**Who it is for:** the analysis script (Tue 29 task) and the paper writer, who need every number to trace back to a stored file; and the owner, who reads a short summary of which questions are covered so far.

**Done means (checks anyone can run):**
1. One command, no network and no keys, rebuilds the tables from `eval_data/reports/r2-*.json` and `eval_data/research/r2/*__test*.jsonl` (or whatever names the test runs use). It finishes in seconds. Running it twice gives byte-identical output.
2. On today's data the table has **40 rows** for Gemini / retrieval / fixes off, one per id in `drift_test_stepA.ids`, and none for the other 80 ids. The summary says "40 of 120 covered" for that writer and condition.
3. Each row carries the question's frozen metadata from `drift_test.json` (category, drift, hard_kind, multi_page, design_fact_overlap, human_edited, number of key facts). It also carries the run's identity (writer model id or Ollama digest, retrieval or closed-book, fixes setting, source file, run time) and its answer status (answered / refusal / out of scope, using the pipeline's own `is_non_answer` rules). Last come its stored scores: faithfulness, coverage, answer_correctness, context recall and precision, and answer_relevance. Counts already stated in the stored reasoning are pulled out too: facts missing or contradicted, and claims unsupported. A metric marked not applicable stays empty, never 0.
4. Columns whose inputs don't exist yet are left empty and marked as missing in the summary, never guessed. These are the A2 label (correct / incomplete / memory-driven wrong, which needs the key-fact `answer_correct` judge and the closed-book answer) and anything for writers not yet scored. Today's report has no `answer_correct` metric, so that label is empty on all 40 rows.
5. Adding a second report (for example, the next 80 Gemini questions) adds its rows with no code change. The command stops with a clear message if a report's dataset fingerprint doesn't match the frozen test set, if the same question × writer × condition shows up in two files, or if a file's fixes setting can't be determined.
6. Unit tests on small made-up reports cover the checks above, and the repo's lint, typecheck and tests pass in CI.
7. The frozen test set, its SHA-256 file, the analysis plan and every stored report and answer file are unchanged (git diff shows no edits to them).

**Out of scope:** the H4–H6 tests and RQ3 counts themselves (the Tue 29 analysis script). Also out: figures, any new model call (judging, closed-book, local runs), changing any metric or prompt, re-scoring stored answers, the reproducibility package, and anything in the live answer path or console.

**Money:** none · **Laptop load:** none (reads JSON files, seconds, no Ollama) · **Live site:** not affected

**Questions only the owner can answer:**
1. Should the generated tables be committed to the repo, so the paper's numbers have a fixed file to point to, or rebuilt on demand and left out of git?
2. Today's report scores correctness against the full reference answer (answer_correctness), not the A2 key facts. Should the tables show that score in the meantime, clearly labelled as not the A2 label? Or should the correctness column stay empty until the key-fact judge runs, which is a later paid step?
