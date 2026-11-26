"""Run a suite: render prompts, call the model (through the cache), score."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

import yaml

from .judge import Judge, calibration_report
from .metrics import build_metrics
from .providers import CachedProvider, ResponseCache, build_provider
from .stats import mean, percentile


def render(template: str, values: dict) -> str:
    """Fill {placeholders} that name an input field; leave every other brace alone,
    so prompts can contain literal JSON examples."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values[m.group(1)]) if m.group(1) in values else m.group(0), template)


def load_suite(path: str | Path) -> dict:
    path = Path(path)
    suite = yaml.safe_load(path.read_text(encoding="utf-8"))
    suite["_dir"] = path.parent
    return suite


def load_cases(suite: dict, limit: int | None = None) -> list[dict]:
    p = suite["_dir"] / suite["dataset"]
    cases = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    return cases[:limit] if limit else cases


def _provider(suite: dict, spec: dict, replay: bool) -> CachedProvider:
    cache = ResponseCache(suite["_dir"] / suite.get("cache", "cache/responses.jsonl"))
    return CachedProvider(build_provider(spec), cache, replay=replay)


def _progress(i: int, n: int, label: str):
    sys.stderr.write(f"\r  {label}: {i}/{n}")
    sys.stderr.flush()
    if i == n:
        sys.stderr.write("\n")


def run_suite(suite_path: str | Path, prompt: str | None = None, replay: bool = False,
              limit: int | None = None, model: str | None = None, quiet: bool = False) -> dict:
    suite = load_suite(suite_path)
    spec = dict(suite["provider"])
    if model:
        spec["model"] = model
    llm = _provider(suite, spec, replay)
    prompt_file = prompt or suite["prompt"]
    template = (suite["_dir"] / prompt_file).read_text(encoding="utf-8")
    system = suite.get("system")
    metrics = build_metrics(suite.get("metrics", []), suite["_dir"])
    judge = None
    if suite.get("judge"):
        jspec = dict(suite["judge"].get("provider", spec))
        judge = Judge(_provider(suite, jspec, replay), suite["judge"]["criteria"], suite["judge"].get("mode", "checklist"))
    cases = load_cases(suite, limit)

    rows = []
    for i, case in enumerate(cases, 1):
        rendered = render(template, case["input"])
        comp = llm.complete(rendered, system=system, json_mode=bool(suite.get("json_mode")))
        scores = {m.name: m.score(comp.text, case) for m in metrics}
        if judge:
            verdicts, _ = judge.grade(rendered, comp.text)
            for k, v in verdicts.items():
                scores[f"judge_{k}"] = v
        rows.append({
            "id": case["id"], "tags": case.get("tags", []), "output": comp.text, "scores": scores,
            "latency_ms": comp.latency_ms, "prompt_tokens": comp.prompt_tokens,
            "completion_tokens": comp.completion_tokens, "cached": comp.cached,
        })
        if not quiet:
            _progress(i, len(cases), f"{suite['name']} [{Path(prompt_file).stem}]")

    return _summarise(suite, prompt_file, template, llm.label, rows, llm)


def _summarise(suite, prompt_file, template, model_label, rows, llm) -> dict:
    metric_names = list(rows[0]["scores"].keys()) if rows else []
    summary = {m: mean([r["scores"][m] for r in rows]) for m in metric_names}
    slices: dict[str, list] = {}
    for r in rows:
        for t in r["tags"]:
            slices.setdefault(t, []).append(r)
    slice_summary = {t: {"n": len(rs), **{m: mean([x["scores"][m] for x in rs]) for m in metric_names}}
                     for t, rs in sorted(slices.items())}
    lat = [r["latency_ms"] for r in rows]
    pt = sum(r["prompt_tokens"] for r in rows)
    ct = sum(r["completion_tokens"] for r in rows)
    price = suite.get("cost", {})
    est_cost = pt / 1000 * price.get("input_per_1k", 0) + ct / 1000 * price.get("output_per_1k", 0)
    return {
        "suite": suite["name"],
        "prompt": str(prompt_file),
        "prompt_sha": hashlib.sha256(template.encode()).hexdigest()[:12],
        "model": model_label,
        "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "n": len(rows),
        "summary": summary,
        "slices": slice_summary,
        "perf": {
            "latency_p50_ms": percentile(lat, 0.5), "latency_p95_ms": percentile(lat, 0.95),
            "prompt_tokens": pt, "completion_tokens": ct,
            "tokens_per_case": (pt + ct) / len(rows) if rows else 0,
            "est_cost_usd": round(est_cost, 4), "price_reference": price.get("label", ""),
            "cache_hits": llm.hits, "cache_misses": llm.misses,
        },
        "cases": rows,
    }


def run_calibration(suite_path: str | Path, replay: bool = False, limit: int | None = None, quiet: bool = False,
                    mode: str | None = None) -> dict:
    """Grade pre-written responses with known labels to measure judge reliability."""
    suite = load_suite(suite_path)
    jspec = dict(suite["judge"]["provider"])
    mode = mode or suite["judge"].get("mode", "checklist")
    judge = Judge(_provider(suite, jspec, replay), suite["judge"]["criteria"], mode)
    cases = load_cases(suite, limit)
    verdicts, rows = [], []
    for i, c in enumerate(cases, 1):
        v, _comp = judge.grade(c["context"], c["response"])
        verdicts.append(v)
        rows.append({"id": c["id"], "labels": c["labels"], "verdicts": v, "defect": c.get("defect")})
        if not quiet:
            _progress(i, len(cases), f"{suite['name']} judge calibration")
    ids = [cr["id"] for cr in suite["judge"]["criteria"]]
    rep = calibration_report(cases, verdicts, ids)
    # which planted defect types the judge misses most
    by_defect: dict[str, list[int]] = {}
    for r in rows:
        if r["defect"]:
            crit = r["defect"]["criterion"]
            by_defect.setdefault(r["defect"]["type"], []).append(1 if r["verdicts"][crit] == 0 else 0)
    rep["defect_types"] = {k: {"n": len(v), "caught": sum(v), "recall": sum(v) / len(v)} for k, v in sorted(by_defect.items())}
    rep.update({"suite": suite["name"], "judge_model": f"{jspec.get('type', 'ollama')}:{jspec['model']}", "judge_mode": mode,
                "n": len(cases), "cases": rows,
                "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
    return rep
