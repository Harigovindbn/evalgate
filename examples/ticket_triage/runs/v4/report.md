## ❌ evalgate: FAIL — `ticket_triage`

Baseline `prompts/v1.txt` (24e007c49491) vs candidate `prompts/v4.txt` (cf9bb18520ac) on `ollama:llama3.2:3b`, 150 paired cases.

**Regressions**

- `overall` order_id fell 13.3% (95% CI -21.3% to -5.3%, McNemar p=0.002)
- `slice:priority:low` order_id on 'priority:low' fell 100.0% (100% -> 0%, 23 cases newly failing, n=23)
- `slice:category:product_question` order_id on 'category:product_question' fell 96.0% (96% -> 0%, 24 cases newly failing, n=25)
- `slice:category:account` order_id on 'category:account' fell 20.0% (20% -> 0%, 5 cases newly failing, n=25)

**Improvements**

- `overall` schema_valid rose 8.7% (95% CI +4.0% to +13.3%)
- `overall` priority rose 12.0% (95% CI +6.7% to +17.3%)

| Metric | Baseline | Candidate | Change | 95% CI | p (McNemar) |
|---|---:|---:|---:|---|---:|
| valid_json | 100.0% | 100.0% | +0.0% | +0.0% to +0.0% | 1.000 |
| schema_valid | 83.3% | 92.0% | +8.7% | +4.0% to +13.3% | 0.001 |
| category | 95.3% | 96.0% | +0.7% | -2.0% to +3.3% | 1.000 |
| priority | 56.0% | 68.0% | +12.0% | +6.7% to +17.3% | 0.000 |
| order_id | 62.0% | 48.7% | -13.3% | -21.3% to -5.3% | 0.002 |

| Performance | Baseline | Candidate | Change |
|---|---:|---:|---:|
| latency_p95_ms | 3080 | 3399 | +10% |
| tokens_per_case | 310 | 329 | +6% |

<details><summary>Per-slice results</summary>

| Slice | n | valid_json | schema_valid | category | priority | order_id |
|---|---:|---:|---:|---:|---:|---:|
| category:account | 25 | 100.0% → 100.0% | 84.0% → 100.0% | 100.0% → 100.0% | 84.0% → 96.0% | 20.0% → 0.0% |
| category:cancellation | 25 | 100.0% → 100.0% | 76.0% → 88.0% | 100.0% → 100.0% | 40.0% → 60.0% | 68.0% → 80.0% |
| category:order_status | 25 | 100.0% → 100.0% | 84.0% → 84.0% | 72.0% → 80.0% | 32.0% → 48.0% | 60.0% → 60.0% |
| category:product_question | 25 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 92.0% → 92.0% | 96.0% → 0.0% |
| category:refund | 25 | 100.0% → 100.0% | 68.0% → 88.0% | 100.0% → 96.0% | 60.0% → 68.0% | 52.0% → 72.0% |
| category:shipping_damage | 25 | 100.0% → 100.0% | 88.0% → 92.0% | 100.0% → 100.0% | 28.0% → 44.0% | 76.0% → 80.0% |
| no_order_id | 15 | 100.0% → 100.0% | 100.0% → 100.0% | 86.7% → 100.0% | 40.0% → 53.3% | 0.0% → 0.0% |
| order_id_reformatted | 54 | 100.0% → 100.0% | 61.1% → 77.8% | 96.3% → 94.4% | 42.6% → 59.3% | 61.1% → 77.8% |
| priority:high | 20 | 100.0% → 100.0% | 95.0% → 100.0% | 90.0% → 90.0% | 85.0% → 100.0% | 40.0% → 45.0% |
| priority:low | 23 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 0.0% |
| priority:normal | 63 | 100.0% → 100.0% | 81.0% → 88.9% | 96.8% → 98.4% | 4.8% → 28.6% | 65.1% → 71.4% |
| priority:urgent | 44 | 100.0% → 100.0% | 72.7% → 88.6% | 93.2% → 93.2% | 93.2% → 93.2% | 47.7% → 43.2% |
| signal:chargeback | 8 | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 100.0% → 100.0% | 62.5% → 62.5% |
| signal:deadline | 9 | 100.0% → 100.0% | 88.9% → 100.0% | 88.9% → 77.8% | 77.8% → 100.0% | 44.4% → 55.6% |
| signal:fraud | 8 | 100.0% → 100.0% | 87.5% → 87.5% | 87.5% → 100.0% | 87.5% → 100.0% | 37.5% → 37.5% |
| signal:legal | 10 | 100.0% → 100.0% | 60.0% → 90.0% | 100.0% → 100.0% | 100.0% → 100.0% | 50.0% → 40.0% |
| signal:repeat | 11 | 100.0% → 100.0% | 100.0% → 100.0% | 90.9% → 100.0% | 90.9% → 100.0% | 36.4% → 36.4% |
| signal:safety | 18 | 100.0% → 100.0% | 61.1% → 83.3% | 88.9% → 83.3% | 88.9% → 83.3% | 44.4% → 38.9% |

</details>

Cases that newly fail `order_id`: T004, T005, T011, T017, T023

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
