## ❌ evalgate: FAIL — `ticket_triage`

Baseline `prompts/v1.txt` (24e007c49491) vs candidate `prompts/v3.txt` (3d8543df16c3) on `ollama:llama3.2:3b`, 150 paired cases.

**Regressions**

- `overall` category fell 14.0% (95% CI -19.3% to -8.7%, McNemar p=0.000)
- `perf` tokens_per_case grew 35% (310 -> 419), budget is +25%
- `slice:category:order_status` category on 'category:order_status' fell 40.0% (72% -> 32%, 10 cases newly failing, n=25)
- `slice:signal:safety` category on 'signal:safety' fell 38.9% (89% -> 50%, 7 cases newly failing, n=18)
- `slice:category:account` category on 'category:account' fell 20.0% (100% -> 80%, 5 cases newly failing, n=25)
- `slice:category:refund` category on 'category:refund' fell 20.0% (100% -> 80%, 5 cases newly failing, n=25)
- `slice:priority:urgent` category on 'priority:urgent' fell 18.2% (93% -> 75%, 8 cases newly failing, n=44)
- `slice:order_id_reformatted` category on 'order_id_reformatted' fell 16.7% (96% -> 80%, 9 cases newly failing, n=54)
- ...and 4 more slice regressions (see the per-slice table)

**Improvements**

- `overall` schema_valid rose 16.0% (95% CI +10.0% to +22.7%)
- `overall` priority rose 13.3% (95% CI +6.0% to +20.7%)
- `overall` order_id rose 27.3% (95% CI +20.0% to +34.7%)

| Metric | Baseline | Candidate | Change | 95% CI | p (McNemar) |
|---|---:|---:|---:|---|---:|
| valid_json | 100.0% | 100.0% | +0.0% | +0.0% to +0.0% | 1.000 |
| schema_valid | 83.3% | 99.3% | +16.0% | +10.0% to +22.7% | 0.000 |
| category | 95.3% | 81.3% | -14.0% | -19.3% to -8.7% | 0.000 |
| priority | 56.0% | 69.3% | +13.3% | +6.0% to +20.7% | 0.001 |
| order_id | 62.0% | 89.3% | +27.3% | +20.0% to +34.7% | 0.000 |

| Performance | Baseline | Candidate | Change |
|---|---:|---:|---:|
| latency_p95_ms | 3080 | 3246 | +5% |
| tokens_per_case | 310 | 419 | +35% |

<details><summary>Per-slice results</summary>

| Slice | n | valid_json | schema_valid | category | priority | order_id |
|---|---:|---:|---:|---:|---:|---:|
| category:account | 25 | 100.0% → 100.0% | 84.0% → 100.0% | 100.0% → 80.0% | 84.0% → 68.0% | 20.0% → 80.0% |
| category:cancellation | 25 | 100.0% → 100.0% | 76.0% → 100.0% | 100.0% → 96.0% | 40.0% → 68.0% | 68.0% → 92.0% |
| category:order_status | 25 | 100.0% → 100.0% | 84.0% → 96.0% | 72.0% → 32.0% | 32.0% → 24.0% | 60.0% → 92.0% |
| category:product_question | 25 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 92.0% → 92.0% | 96.0% → 100.0% |
| category:refund | 25 | 100.0% → 100.0% | 68.0% → 100.0% | 100.0% → 80.0% | 60.0% → 68.0% | 52.0% → 84.0% |
| category:shipping_damage | 25 | 100.0% → 100.0% | 88.0% → 100.0% | 100.0% → 100.0% | 28.0% → 96.0% | 76.0% → 88.0% |
| no_order_id | 15 | 100.0% → 100.0% | 100.0% → 93.3% | 86.7% → 73.3% | 40.0% → 60.0% | 0.0% → 26.7% |
| order_id_reformatted | 54 | 100.0% → 100.0% | 61.1% → 100.0% | 96.3% → 79.6% | 42.6% → 61.1% | 61.1% → 100.0% |
| priority:high | 20 | 100.0% → 100.0% | 95.0% → 100.0% | 90.0% → 75.0% | 85.0% → 80.0% | 40.0% → 95.0% |
| priority:low | 23 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% |
| priority:normal | 63 | 100.0% → 100.0% | 81.0% → 98.4% | 96.8% → 81.0% | 4.8% → 44.4% | 65.1% → 88.9% |
| priority:urgent | 44 | 100.0% → 100.0% | 72.7% → 100.0% | 93.2% → 75.0% | 93.2% → 84.1% | 47.7% → 81.8% |
| signal:chargeback | 8 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 62.5% → 100.0% |
| signal:deadline | 9 | 100.0% → 100.0% | 88.9% → 100.0% | 88.9% → 66.7% | 77.8% → 88.9% | 44.4% → 88.9% |
| signal:fraud | 8 | 100.0% → 100.0% | 87.5% → 100.0% | 87.5% → 75.0% | 87.5% → 75.0% | 37.5% → 100.0% |
| signal:legal | 10 | 100.0% → 100.0% | 60.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 50.0% → 80.0% |
| signal:repeat | 11 | 100.0% → 100.0% | 100.0% → 100.0% | 90.9% → 81.8% | 90.9% → 72.7% | 36.4% → 100.0% |
| signal:safety | 18 | 100.0% → 100.0% | 61.1% → 100.0% | 88.9% → 50.0% | 88.9% → 72.2% | 44.4% → 66.7% |

</details>

Cases that newly fail `category`: T013, T016, T032, T043, T049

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
