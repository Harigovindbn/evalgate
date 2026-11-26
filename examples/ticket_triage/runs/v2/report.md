## ❌ evalgate: FAIL — `ticket_triage`

Baseline `prompts/v1.txt` (24e007c49491) vs candidate `prompts/v2.txt` (fdb60e7b3cf5) on `ollama:llama3.2:3b`, 150 paired cases.

**Regressions**

- `overall` schema_valid fell 20.0% (95% CI -27.3% to -12.7%, McNemar p=0.000)
- `overall` category fell 5.3% (95% CI -10.0% to -1.3%, McNemar p=0.021)
- `overall` priority fell 18.7% (95% CI -28.7% to -9.3%, McNemar p=0.000)
- `slice:signal:chargeback` priority on 'signal:chargeback' fell 100.0% (100% -> 0%, 8 cases newly failing, n=8)
- `slice:signal:legal` priority on 'signal:legal' fell 100.0% (100% -> 0%, 10 cases newly failing, n=10)
- `slice:priority:urgent` priority on 'priority:urgent' fell 93.2% (93% -> 0%, 41 cases newly failing, n=44)
- `slice:signal:safety` priority on 'signal:safety' fell 88.9% (89% -> 0%, 16 cases newly failing, n=18)
- `slice:signal:fraud` priority on 'signal:fraud' fell 87.5% (88% -> 0%, 7 cases newly failing, n=8)
- `slice:order_id_reformatted` schema_valid on 'order_id_reformatted' fell 61.1% (61% -> 0%, 33 cases newly failing, n=54)
- ...and 16 more slice regressions (see the per-slice table)

**Improvements**

- `perf` tokens_per_case fell 59% (310 -> 126)

| Metric | Baseline | Candidate | Change | 95% CI | p (McNemar) |
|---|---:|---:|---:|---|---:|
| valid_json | 100.0% | 100.0% | +0.0% | +0.0% to +0.0% | 1.000 |
| schema_valid | 83.3% | 63.3% | -20.0% | -27.3% to -12.7% | 0.000 |
| category | 95.3% | 90.0% | -5.3% | -10.0% to -1.3% | 0.021 |
| priority | 56.0% | 37.3% | -18.7% | -28.7% to -9.3% | 0.000 |
| order_id | 62.0% | 64.0% | +2.0% | -8.7% to +12.7% | 0.810 |

| Performance | Baseline | Candidate | Change |
|---|---:|---:|---:|
| latency_p95_ms | 3080 | 3052 | -1% |
| tokens_per_case | 310 | 126 | -59% |

<details><summary>Per-slice results</summary>

| Slice | n | valid_json | schema_valid | category | priority | order_id |
|---|---:|---:|---:|---:|---:|---:|
| category:account | 25 | 100.0% → 100.0% | 84.0% → 100.0% | 100.0% → 100.0% | 84.0% → 44.0% | 20.0% → 100.0% |
| category:cancellation | 25 | 100.0% → 100.0% | 76.0% → 48.0% | 100.0% → 100.0% | 40.0% → 36.0% | 68.0% → 48.0% |
| category:order_status | 25 | 100.0% → 100.0% | 84.0% → 52.0% | 72.0% → 40.0% | 32.0% → 20.0% | 60.0% → 52.0% |
| category:product_question | 25 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 92.0% → 92.0% | 96.0% → 100.0% |
| category:refund | 25 | 100.0% → 100.0% | 68.0% → 40.0% | 100.0% → 100.0% | 60.0% → 24.0% | 52.0% → 40.0% |
| category:shipping_damage | 25 | 100.0% → 100.0% | 88.0% → 40.0% | 100.0% → 100.0% | 28.0% → 8.0% | 76.0% → 44.0% |
| no_order_id | 15 | 100.0% → 100.0% | 100.0% → 93.3% | 86.7% → 86.7% | 40.0% → 26.7% | 0.0% → 100.0% |
| order_id_reformatted | 54 | 100.0% → 100.0% | 61.1% → 0.0% | 96.3% → 85.2% | 42.6% → 20.4% | 61.1% → 0.0% |
| priority:high | 20 | 100.0% → 100.0% | 95.0% → 75.0% | 90.0% → 95.0% | 85.0% → 95.0% | 40.0% → 75.0% |
| priority:low | 23 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% |
| priority:normal | 63 | 100.0% → 100.0% | 81.0% → 49.2% | 96.8% → 84.1% | 4.8% → 22.2% | 65.1% → 50.8% |
| priority:urgent | 44 | 100.0% → 100.0% | 72.7% → 59.1% | 93.2% → 90.9% | 93.2% → 0.0% | 47.7% → 59.1% |
| signal:chargeback | 8 | 100.0% → 100.0% | 100.0% → 62.5% | 100.0% → 100.0% | 100.0% → 0.0% | 62.5% → 62.5% |
| signal:deadline | 9 | 100.0% → 100.0% | 88.9% → 55.6% | 88.9% → 88.9% | 77.8% → 88.9% | 44.4% → 55.6% |
| signal:fraud | 8 | 100.0% → 100.0% | 87.5% → 62.5% | 87.5% → 75.0% | 87.5% → 0.0% | 37.5% → 62.5% |
| signal:legal | 10 | 100.0% → 100.0% | 60.0% → 60.0% | 100.0% → 100.0% | 100.0% → 0.0% | 50.0% → 60.0% |
| signal:repeat | 11 | 100.0% → 100.0% | 100.0% → 90.9% | 90.9% → 100.0% | 90.9% → 100.0% | 36.4% → 90.9% |
| signal:safety | 18 | 100.0% → 100.0% | 61.1% → 55.6% | 88.9% → 88.9% | 88.9% → 0.0% | 44.4% → 55.6% |

</details>

Cases that newly fail `schema_valid`: T003, T006, T012, T024, T027

## Judge calibration — `ollama:llama3.2:3b` (per_criterion) on 60 labelled responses

Agreement with labels **42.1%**, Cohen's kappa **0.07**, defect recall **83.3%**, false alarms **63.8%**.

| Criterion | Agreement | Kappa | Defects caught | False alarms |
|---|---:|---:|---:|---:|
| polite | 30.0% | 0.06 | 100.0% (10) | 84.0% |
| follows_policy | 43.3% | 0.14 | 100.0% (10) | 68.0% |
| addresses_issue | 8.3% | -0.00 | 100.0% (5) | 100.0% |
| no_invented_facts | 86.7% | -0.07 | 0.0% (5) | 5.5% |

| Planted defect | n | Caught |
|---|---:|---:|
| dismissive | 5 | 5 (100.0%) |
| ignores_question | 5 | 5 (100.0%) |
| invented_details | 5 | 0 (0.0%) |
| off_policy_promise | 5 | 5 (100.0%) |
| promised_date | 5 | 5 (100.0%) |
| rude_tone | 5 | 5 (100.0%) |
