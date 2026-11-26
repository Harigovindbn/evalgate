## ❌ evalgate: FAIL — `ticket_triage`

Baseline `prompts/v1.txt` (24e007c49491) vs candidate `prompts/v5.txt` (807e6b9c61cb) on `ollama:llama3.2:3b`, 150 paired cases.

**Regressions**

- `slice:signal:safety` category on 'signal:safety' fell 16.7% (89% -> 72%, 3 cases newly failing, n=18)

**Improvements**

- `overall` priority rose 8.0% (95% CI +3.3% to +13.3%)
- `overall` order_id rose 12.7% (95% CI +6.7% to +19.3%)

| Metric | Baseline | Candidate | Change | 95% CI | p (McNemar) |
|---|---:|---:|---:|---|---:|
| valid_json | 100.0% | 100.0% | +0.0% | +0.0% to +0.0% | 1.000 |
| schema_valid | 83.3% | 87.3% | +4.0% | -1.3% to +10.0% | 0.238 |
| category | 95.3% | 95.3% | +0.0% | -3.3% to +3.3% | 1.000 |
| priority | 56.0% | 64.0% | +8.0% | +3.3% to +13.3% | 0.004 |
| order_id | 62.0% | 74.7% | +12.7% | +6.7% to +19.3% | 0.000 |

| Performance | Baseline | Candidate | Change |
|---|---:|---:|---:|
| latency_p95_ms | 3080 | 3483 | +13% |
| tokens_per_case | 310 | 348 | +12% |

<details><summary>Per-slice results</summary>

| Slice | n | valid_json | schema_valid | category | priority | order_id |
|---|---:|---:|---:|---:|---:|---:|
| category:account | 25 | 100.0% → 100.0% | 84.0% → 80.0% | 100.0% → 100.0% | 84.0% → 88.0% | 20.0% → 64.0% |
| category:cancellation | 25 | 100.0% → 100.0% | 76.0% → 88.0% | 100.0% → 100.0% | 40.0% → 56.0% | 68.0% → 80.0% |
| category:order_status | 25 | 100.0% → 100.0% | 84.0% → 88.0% | 72.0% → 84.0% | 32.0% → 40.0% | 60.0% → 64.0% |
| category:product_question | 25 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 92.0% → 92.0% | 96.0% → 100.0% |
| category:refund | 25 | 100.0% → 100.0% | 68.0% → 84.0% | 100.0% → 88.0% | 60.0% → 68.0% | 52.0% → 68.0% |
| category:shipping_damage | 25 | 100.0% → 100.0% | 88.0% → 84.0% | 100.0% → 100.0% | 28.0% → 40.0% | 76.0% → 72.0% |
| no_order_id | 15 | 100.0% → 100.0% | 100.0% → 100.0% | 86.7% → 100.0% | 40.0% → 53.3% | 0.0% → 0.0% |
| order_id_reformatted | 54 | 100.0% → 100.0% | 61.1% → 74.1% | 96.3% → 92.6% | 42.6% → 50.0% | 61.1% → 74.1% |
| priority:high | 20 | 100.0% → 100.0% | 95.0% → 90.0% | 90.0% → 95.0% | 85.0% → 100.0% | 40.0% → 65.0% |
| priority:low | 23 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% |
| priority:normal | 63 | 100.0% → 100.0% | 81.0% → 84.1% | 96.8% → 98.4% | 4.8% → 19.0% | 65.1% → 76.2% |
| priority:urgent | 44 | 100.0% → 100.0% | 72.7% → 84.1% | 93.2% → 88.6% | 93.2% → 93.2% | 47.7% → 63.6% |
| signal:chargeback | 8 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 62.5% → 75.0% |
| signal:deadline | 9 | 100.0% → 100.0% | 88.9% → 88.9% | 88.9% → 88.9% | 77.8% → 100.0% | 44.4% → 44.4% |
| signal:fraud | 8 | 100.0% → 100.0% | 87.5% → 87.5% | 87.5% → 100.0% | 87.5% → 100.0% | 37.5% → 37.5% |
| signal:legal | 10 | 100.0% → 100.0% | 60.0% → 90.0% | 100.0% → 100.0% | 100.0% → 100.0% | 50.0% → 70.0% |
| signal:repeat | 11 | 100.0% → 100.0% | 100.0% → 90.9% | 90.9% → 100.0% | 90.9% → 100.0% | 36.4% → 81.8% |
| signal:safety | 18 | 100.0% → 100.0% | 61.1% → 72.2% | 88.9% → 72.2% | 88.9% → 83.3% | 44.4% → 66.7% |

</details>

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
