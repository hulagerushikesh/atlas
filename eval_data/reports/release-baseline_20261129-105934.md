| Metric | release-baseline |
| --- | --- |
| context_precision | 0.4426 *(over 36 of 40; 4 n/a)* |
| context_recall | 0.9583 *(over 36 of 40; 4 n/a)* |
| faithfulness | 0.9748 *(over 37 of 40; 3 n/a)* |
| answer_relevance | 0.8565 *(over 37 of 40; 3 n/a)* |
| answer_correctness | 0.7522 |

*40 samples · 110.4s · 393,790 tokens*

| Model | Calls | Prompt | Completion | Est. cost |
| --- | ---: | ---: | ---: | ---: |
| gemini-3.1-flash-lite (chat) | 280 | 350,168 | 39,244 | $0.1464 |
| gemini-embedding-001 (embedding) | 94 | 4,378 | — | $0.0007 |
| **total** | **374** | **354,546** | **39,244** | **$0.1471** (~₹12.94) |

**Cost per query: $0.00235** (~₹0.21) — the pipeline's own calls, judges excluded. The judges added $0.0531 to this run, which is why the total above is not `n x` this number.

*estimated from list prices at 88 ₹/$; the ratio between two runs is the part to trust*

| Stage | p50 ms | p95 ms |
| --- | --- | --- |
| retrieval | 1653 | 3808 |
| faithfulness | 1520 | 2105 |
| grading | 1364 | 4078 |
| generation | 1086 | 1483 |
| routing | 949 | 1449 |
| decompose | 929 | 1391 |
| **total** | **6683** | **11550** |

*per-sample latency, 40 samples; the run's own 110.4s is concurrency-wide and not comparable*