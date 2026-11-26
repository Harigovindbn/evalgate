# evalgate

**Catch LLM prompt and model regressions before they ship.** evalgate runs a candidate prompt or model and the current one on the same labelled cases. It reports which changes are statistically real, including drops hidden inside small groups of cases. It checks whether your LLM judge can be trusted, and it fails the pull request when quality drops.

[![CI](https://github.com/Harigovindbn/evalgate/actions/workflows/ci.yml/badge.svg)](https://github.com/Harigovindbn/evalgate/actions/workflows/ci.yml)

Python · Ollama (free, local) or any OpenAI-compatible API · pytest · GitHub Actions

---

## Why

Teams change prompts all the time: shorter to save tokens, new rules, a cheaper model. Most check a handful of examples by eye and ship. Three things go wrong:

1. **Averages hide damage.** Overall accuracy can stay flat while one important group of cases (urgent tickets, say) collapses.
2. **Small differences are noise.** On 150 cases, a 2-point change can be chance. You need a significance test, not a gut feeling.
3. **LLM judges are trusted blindly.** "GPT/Llama graded it 4/5" means nothing until you know how often the judge agrees with a human.

evalgate makes all three checks automatic and puts the result on the pull request.

## Results on a real model

The demo suite triages 150 labelled customer-support tickets into **category**, **priority** and **order id**, using `llama3.2:3b` running locally through Ollama (temperature 0). `v1` is the current prompt. Each later version is a realistic change someone might want to ship.

| Prompt | Change | Category | Priority | Order id | Tokens / case | Gate |
|---|---|---:|---:|---:|---:|:---:|
| **v1** | current prompt (baseline) | 95.3% | 56.0% | 62.0% | 310 | n/a |
| **v2** | "shorter prompt to cut cost" | 90.0% | 37.3% | 64.0% | 126 (−59%) | ❌ |
| **v3** | fix order ids + over-escalation, add examples | 81.3% | 69.3% | 89.3% | 419 (+35%) | ❌ |
| **v4** | add category definitions, drop examples | 96.0% | 68.0% | 48.7% | 329 (+6%) | ❌ |
| **v5** | v4 + "never invent an order id" | 95.3% | 64.0% | 74.7% | 348 (+12%) | ❌ |

What the gate caught, all from real model output:

- **v2 saves 59% of tokens but misses every urgent ticket.** Overall priority fell 18.7 points (95% CI −28.7 to −9.3, McNemar p < 0.001). Inside the `priority:urgent` slice it fell from **93% to 0%**: safety hazards, chargebacks, legal threats and fraud all became "normal".
- **v1 itself had two bugs.** The model copied the example `order #123456` from the prompt and returned `ORD-123456` for **36 tickets that had no order number**. It also marked 42 of 63 normal tickets as "high".
- **v3 fixed both bugs** (order id +27.3 points, priority +13.3) **but broke categories.** "Where is my order?" tickets became product questions (72% → 32%), and it went over the 25% token budget.
- **v4 fixed categories, but the model invented `ORD-123456` for all 50 account and product tickets.** These have no order number, and v4 never mentions those digits, so the placeholder comes from the model itself.
- **v5 is the best candidate.** Priority is up 8.0 points and order id up 12.7 (both significant), with category unchanged and tokens up 12%. **It is held on one slice:** 3 safety tickets went from "refund" to "shipping_damage". Reading them shows the cause is the test data, not the prompt. The generator attaches "it started smoking" to a refund question, and either label is defensible. The right fix is to the dataset, and the gate made that visible instead of letting it pass silently.

Each step took one prompt edit and one command. Without per-slice checks, v2 looks like a reasonable cost saving and v4 looks like a clear win.

### Can the judge be trusted?

`evalgate calibrate` grades 60 drafted support replies whose correct verdicts are known. 30 are clean; 30 each contain one planted defect (rude tone, off-policy voucher, promised delivery date, ignoring the question, invented tracking number).

| Judge: `llama3.2:3b` | Agreement | Cohen's kappa | Defects caught | False alarms |
|---|---:|---:|---:|---:|
| One call for the whole checklist | 42.5% | 0.08 | 86.7% | 63.8% |
| One call per criterion | 42.1% | 0.07 | 83.3% | 63.8% |

**A 3B model is not a usable judge for this rubric.** It flags almost every reply: it catches the defects, but it also fails about two-thirds of the good replies, and it caught only 2 of 5 invented tracking numbers (0 of 5 when asked one criterion at a time). Asking about one criterion at a time did not help overall either. Kappa should be at least 0.6 before a judge's scores gate anything, so this demo gates on deterministic metrics only, and `evalgate calibrate --min-kappa 0.6` would fail the build. The point of calibration is to find this out before you trust the number.

## How it works

```mermaid
flowchart LR
    D[(Labelled cases<br/>JSONL + tags)] --> R[Runner]
    P1[Baseline prompt] --> R
    P2[Candidate prompt] --> R
    R <--> C[(Response cache<br/>sha256 of model + prompt + params)]
    C <--> M[Ollama / OpenAI-compatible API]
    R --> S[Metrics<br/>JSON, schema, field match, judge]
    S --> G{Gate}
    G -->|paired bootstrap CI<br/>McNemar exact test| O[Overall]
    G -->|min n, min flips| SL[Slices by tag]
    G -->|p95 latency, tokens| PF[Budget]
    G --> REP[Markdown for the PR<br/>+ HTML report]
```

- **Paired statistics.** Both prompts run on the same cases, so evalgate compares them case by case: a paired bootstrap 95% CI for every metric and McNemar's exact test for pass/fail metrics. A drop only counts if it is bigger than the allowed margin *and* statistically real.
- **Slices.** Every case carries tags (`category:refund`, `signal:safety`...). A slice fails if it drops by at least `max_slice_drop` *and* at least `min_flips` cases went from pass to fail, so one noisy case can't fail a build.
- **Cache and replay.** Each response is stored under a hash of provider, model, prompt and parameters. A live run fills the cache; CI replays it with `--replay`, so the gate is deterministic, needs no GPU or API key, and costs nothing. A prompt change without a recorded run fails loudly instead of silently calling a model.
- **Budgets.** p95 latency and tokens per case are gated too (v3 was rejected partly on cost).
- **Judge calibration.** Measures agreement, kappa, defect recall and false alarms against labelled data, per criterion and per defect type.

## Quick start

```bash
pip install -e ".[dev]"
ollama pull llama3.2:3b        # free, runs locally

cd examples/ticket_triage
evalgate gate evalgate.yaml --baseline prompts/v1.txt --candidate prompts/v2.txt --out-dir runs/v2
evalgate calibrate judge_calibration.yaml --mode per_criterion --out runs/calibration.json
```

On Windows, `run_demo.bat` runs everything above and opens the HTML report. With the committed cache, add `--replay` to reproduce every number in this README in seconds without a model.

### Write your own suite

```yaml
name: ticket_triage
dataset: data/tickets.jsonl          # {"id", "input": {...}, "expected": {...}, "tags": [...]}
prompt: prompts/v1.txt               # {ticket} is filled from input; literal JSON braces are fine
json_mode: true
provider: {type: ollama, model: llama3.2:3b, temperature: 0, max_tokens: 120}
metrics:
  - {name: valid_json, type: json_valid}
  - {name: schema_valid, type: json_schema, schema: schema.json}
  - {name: priority, type: field_match, field: priority}
gate: {max_drop: 0.02, max_slice_drop: 0.15, min_slice_n: 5, min_flips: 3, max_tokens_increase_pct: 25}
```

Swap `type: ollama` for `type: openai` (with `base_url` and `api_key_env`) to use OpenAI, Groq, vLLM, LM Studio or any OpenAI-compatible endpoint.

### In CI

`.github/workflows/ci.yml` runs ruff and the unit tests. It then replays the recorded runs and checks that the gate still reaches the expected verdict for every prompt version (`examples/ticket_triage/check_verdicts.py`), writing the comparison to the job summary. In your own repo, run `evalgate gate ... --replay` on every pull request that touches a prompt. The job fails when the candidate regresses.

## Project structure

```
evalgate/
  providers.py   Ollama, OpenAI-compatible and mock providers; response cache and replay
  metrics.py     JSON, schema, field, regex and length metrics
  judge.py       rubric judge (checklist or per-criterion) and calibration (agreement, kappa, recall)
  stats.py       paired bootstrap CI and McNemar exact test
  compare.py     overall, slice and budget gate
  report.py      Markdown for PRs and a standalone HTML report
  runner.py      runs a suite through the cache
  cli.py         evalgate run | compare | calibrate | gate
examples/ticket_triage/
  make_data.py   generates the 150 tickets and 60 judge-calibration replies (seeded)
  prompts/       v1 to v5
  cache/         recorded llama3.2:3b responses (lets CI replay)
  runs/          results, comparisons and HTML reports for v2 to v5
tests/           14 unit tests with a mock model (no network)
```

## Limitations

- The tickets are synthetic and template-based. Some stitch unrelated complaints together, which is what held v5. The next step is to fix those labels or add a "defective item" category.
- One model at temperature 0, one run per prompt. Higher temperatures need several runs per case.
- `llama3.2:3b` is small. Bigger models would score higher, but the gate's job is the same: compare versions on the same cases.

## How this was built

I designed and directed this project and built it with Claude (Anthropic's AI assistant) as a coding partner. All model results come from runs on my own laptop with `llama3.2:3b` through Ollama. The recorded responses are committed, so every number above can be reproduced with `--replay`.

Harigovind B Nair · [LinkedIn](https://www.linkedin.com/in/harigovind-b-nair-7b99b0373)
