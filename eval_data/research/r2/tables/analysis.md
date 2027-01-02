# A2 analysis: H4, H5, H6 and RQ3

Written by `scripts/r2_analysis.py`; do not edit by hand. Inputs: `per_question.csv` and `eval_data/research/r2/labels/`. Intervals are 95%.

## H4: memory-driven wrong answers on the 97 changed questions

| Writer | Closed-book old / new / unsure / other | Eligible (old ≥ 25%) | Judged contradicted | Of those: old / other / not wrong | Memory-driven wrong (Wilson) |
|---|---|---|---|---|---|
| gemini-3.1-flash-lite | 42 / 23 / 1 / 31 | yes | 3 | 1 / 1 / 1 | 1 of 97 (1.0%, 0.2–5.6) |
| qwen2.5:3b | 40 / 21 / 5 / 31 | yes | 16 | 7 / 7 / 2 | 5 of 97 (5.2%, 2.2–11.5) |
| llama3.2:latest | 24 / 8 / 24 / 41 | no | 15 | 8 / 5 / 2 | 5 of 97 (5.2%, 2.2–11.5) |

Chi-square across eligible writers (gemini, qwen): 2.75, df 1, p = 0.0971 (asymptotic); permutation p = 0.2114 (20,000 shuffles, seed 20261231). Expected counts are small, so the permutation p is the one to read.

- gemini memory-driven wrong: dt-030; judged contradicted but labelled not wrong: dt-061
- qwen memory-driven wrong: dt-006, dt-017, dt-063, dt-075, dt-078; judged contradicted but labelled not wrong: dt-061, dt-071
- llama memory-driven wrong: dt-002, dt-006, dt-073, dt-089, dt-090; judged contradicted but labelled not wrong: dt-061, dt-086

## H5: coverage vs faithfulness, AUROC for *correct*

Answered, judged rows; paired bootstrap over questions, 10,000 resamples, seed 20261224. Confirmed if the interval of the difference lies above 0.

| Set | Rows | Not correct | AUROC coverage | AUROC faithfulness | Difference | Interval |
|---|---|---|---|---|---|---|
| **Pooled (primary)** | 305 | 64 | 0.682 | 0.760 | -0.078 | -0.177 to 0.015 |
| gemini | 106 | 9 | 0.693 | 0.479 | 0.214 | 0.047 to 0.393 |
| qwen | 93 | 25 | 0.684 | 0.784 | -0.099 | -0.241 to 0.040 |
| llama | 106 | 30 | 0.664 | 0.757 | -0.092 | -0.233 to 0.056 |
| Pooled, without design-fact overlap | 261 | 57 | 0.676 | 0.748 | -0.072 | -0.181 to 0.029 |
| Pooled, 'not wrong' labels counted correct | 305 | 59 | 0.669 | 0.757 | -0.088 | -0.182 to 0.001 |
| gemini, 'not wrong' counted correct (exploratory) | 106 | 8 | 0.651 | 0.480 | 0.172 | -0.010 to 0.362 |
| qwen, 'not wrong' counted correct (exploratory) | 93 | 23 | 0.676 | 0.791 | -0.115 | -0.260 to 0.032 |
| llama, 'not wrong' counted correct (exploratory) | 106 | 28 | 0.655 | 0.742 | -0.087 | -0.233 to 0.067 |

**H5 not confirmed** on the primary pooled set.

## H6: fixes 1 and 2 on Gemini, 120 paired questions

- Incomplete: 6 off, 8 on; better 1, worse 3; one-sided exact McNemar p = 0.9375.
- Answers with an unsupported claim: 4 off, 1 on; change -2.5 points, upper end of the 95% interval +0.8 (must be under +5).
- **H6 not confirmed** (both parts must hold).

## RQ3 (exploratory): unsupported side details, fixes off

| Writer | Answered with claims | With an unsupported claim | Unsupported claims |
|---|---|---|---|
| gemini-3.1-flash-lite | 110 | 4 | 7 |
| qwen2.5:3b | 97 | 55 | 93 |
| llama3.2:latest | 112 | 62 | 147 |
