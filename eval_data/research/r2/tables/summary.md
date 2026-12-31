# Per-question tables: summary

Written by `scripts/r2_tables.py`; do not edit by hand. Rows are in `per_question.csv`.

## Coverage

| writer | mode | fixes | condition | covered | answered | refused | out_of_scope |
|---|---|---|---|---|---|---|---|
| gemini-3.1-flash-lite | closed_book | n/a | final | 97 of 120 covered (97 of 97 changed) | 97 | 0 | 0 |
| gemini-3.1-flash-lite | retrieval | 12 | final | 120 of 120 covered | 112 | 0 | 8 |
| gemini-3.1-flash-lite | retrieval | none | exploratory: keyword_store=memory | 40 of 120 covered | 36 | 1 | 3 |
| gemini-3.1-flash-lite | retrieval | none | final | 120 of 120 covered | 110 | 2 | 8 |
| gemma3:4b | closed_book | n/a | final | 97 of 120 covered (97 of 97 changed) | 97 | 0 | 0 |
| gemma3:4b | retrieval | none | final | 120 of 120 covered | 112 | 0 | 8 |
| llama3.2:latest | closed_book | n/a | final | 97 of 120 covered (97 of 97 changed) | 97 | 0 | 0 |
| llama3.2:latest | retrieval | none | final | 120 of 120 covered | 112 | 0 | 8 |
| qwen2.5:3b | closed_book | n/a | final | 97 of 120 covered (97 of 97 changed) | 97 | 0 | 0 |
| qwen2.5:3b | retrieval | none | final | 120 of 120 covered | 97 | 15 | 8 |

## Sources

- `eval_data/reports/r2-judge-gemini-3.1-flash-lite-fix12-stepA_20261231-132200.json`: 40 rows, run 2026-12-31 13:22:00, gemini-3.1-flash-lite / 12 / keyword_store=qdrant
- `eval_data/reports/r2-judge-gemini-3.1-flash-lite-fix12-stepB1_20261231-132243.json`: 40 rows, run 2026-12-31 13:22:43, gemini-3.1-flash-lite / 12 / keyword_store=qdrant
- `eval_data/reports/r2-judge-gemini-3.1-flash-lite-fix12-stepB2_20261231-132324.json`: 40 rows, run 2026-12-31 13:23:24, gemini-3.1-flash-lite / 12 / keyword_store=qdrant
- `eval_data/reports/r2-judge-llama3.2_latest-stepA_20261231-100907.json`: 40 rows, run 2026-12-31 10:09:07, llama3.2:latest / none / keyword_store=qdrant
- `eval_data/reports/r2-judge-llama3.2_latest-stepB1_20261231-101021.json`: 40 rows, run 2026-12-31 10:10:21, llama3.2:latest / none / keyword_store=qdrant
- `eval_data/reports/r2-judge-llama3.2_latest-stepB2_20261231-102619.json`: 40 rows, run 2026-12-31 10:26:19, llama3.2:latest / none / keyword_store=qdrant
- `eval_data/reports/r2-judge-qwen2.5_3b-stepA_20261231-092915.json`: 40 rows, run 2026-12-31 09:29:15, qwen2.5:3b / none / keyword_store=qdrant
- `eval_data/reports/r2-judge-qwen2.5_3b-stepB1_20261231-093005.json`: 40 rows, run 2026-12-31 09:30:05, qwen2.5:3b / none / keyword_store=qdrant
- `eval_data/reports/r2-judge-qwen2.5_3b-stepB2_20261231-093056.json`: 40 rows, run 2026-12-31 09:30:56, qwen2.5:3b / none / keyword_store=qdrant
- `eval_data/reports/r2-stepA-live_20261230-144304.json`: 40 rows, run 2026-12-30 14:43:04, gemini-3.1-flash-lite / none / keyword_store=qdrant
- `eval_data/reports/r2-stepA_20261230-134516.json`: 40 rows, run 2026-12-30 13:45:16, gemini-3.1-flash-lite / none / keyword_store=memory
- `eval_data/reports/r2-stepB1_20261230-150918.json`: 40 rows, run 2026-12-30 15:09:18, gemini-3.1-flash-lite / none / keyword_store=qdrant
- `eval_data/reports/r2-stepB2_20261230-151919.json`: 40 rows, run 2026-12-30 15:19:19, gemini-3.1-flash-lite / none / keyword_store=qdrant
- `eval_data/research/r2/test-closed__gemini-3.1-flash-lite.jsonl`: 97 rows, serving writer, closed-book
- `eval_data/research/r2/test-closed__gemma3_4b.jsonl`: 97 rows, local writer, closed-book
- `eval_data/research/r2/test-closed__llama3.2_latest.jsonl`: 97 rows, local writer, closed-book
- `eval_data/research/r2/test-closed__qwen2.5_3b.jsonl`: 97 rows, local writer, closed-book
- `eval_data/research/r2/test__gemini-3.1-flash-lite__fix12.jsonl`: 120 rows, serving writer, retrieval
- `eval_data/research/r2/test__gemma3_4b.jsonl`: 120 rows, local writer, retrieval
- `eval_data/research/r2/test__llama3.2_latest.jsonl`: 120 rows, local writer, retrieval
- `eval_data/research/r2/test__qwen2.5_3b.jsonl`: 120 rows, local writer, retrieval

## Empty columns (input does not exist yet)

A metric marked not applicable on a row is also empty, never 0.

- `eval_data/reports/r2-stepA_20261230-134516.json`: `answer_correct` (not in this report), `a2_label` (needs answer_correct)
- `eval_data/research/r2/test-closed__gemini-3.1-flash-lite.jsonl`: every score, count and `a2_label` column (local answers are not scored yet)
- `eval_data/research/r2/test-closed__gemma3_4b.jsonl`: every score, count and `a2_label` column (local answers are not scored yet)
- `eval_data/research/r2/test-closed__llama3.2_latest.jsonl`: every score, count and `a2_label` column (local answers are not scored yet)
- `eval_data/research/r2/test-closed__qwen2.5_3b.jsonl`: every score, count and `a2_label` column (local answers are not scored yet)
- `eval_data/research/r2/test__gemini-3.1-flash-lite__fix12.jsonl`: every score, count and `a2_label` column (local answers are not scored yet)
- `eval_data/research/r2/test__gemma3_4b.jsonl`: every score, count and `a2_label` column (local answers are not scored yet)
- `eval_data/research/r2/test__llama3.2_latest.jsonl`: every score, count and `a2_label` column (local answers are not scored yet)
- `eval_data/research/r2/test__qwen2.5_3b.jsonl`: every score, count and `a2_label` column (local answers are not scored yet)

## Reasoning that did not parse

- none

## Ignored files

- `eval_data/research/r2/design__gemma3_4b.jsonl`: not a test-set file
- `eval_data/research/r2/design__llama3.2_latest.jsonl`: not a test-set file
- `eval_data/research/r2/design__qwen2.5_3b.jsonl`: not a test-set file
- `eval_data/research/r2/design__qwen2.5_3b__fix12.jsonl`: not a test-set file
