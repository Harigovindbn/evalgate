"""Compare a candidate run with a baseline and decide pass/fail.

Rules (all configurable in the suite's `gate:` block):

* Overall regression: a metric drops by more than `max_drop` AND the drop is
  statistically real (paired bootstrap CI entirely below zero, or McNemar
  p < alpha for pass/fail metrics).
* Slice regression: inside a tag slice with at least `min_slice_n` cases, a
  metric drops by at least `max_slice_drop` and at least `min_flips` cases
  went from pass to fail. Averages hide these; slices catch them.
* Performance budget: p95 latency or tokens per case grow beyond the limits.
"""
from __future__ import annotations

from .stats import is_binary, mcnemar_exact, paired_bootstrap_ci

DEFAULT_GATE = {
    "max_drop": 0.02,
    "max_slice_drop": 0.10,
    "min_slice_n": 8,
    "min_flips": 3,
    "alpha": 0.05,
    "max_latency_increase_pct": 50,
    "max_tokens_increase_pct": 25,
}


def compare_runs(base: dict, cand: dict, gate: dict | None = None, metric_gates: dict | None = None) -> dict:
    g = {**DEFAULT_GATE, **(gate or {})}
    metric_gates = metric_gates or {}
    b_by_id = {c["id"]: c for c in base["cases"]}
    pairs = [(b_by_id[c["id"]], c) for c in cand["cases"] if c["id"] in b_by_id]
    if not pairs:
        raise ValueError("baseline and candidate share no case ids")
    metrics = [m for m in cand["summary"] if m in base["summary"]]

    findings, overall = [], {}
    for m in metrics:
        mg = {**g, **metric_gates.get(m, {})}
        bs = [p[0]["scores"][m] for p in pairs]
        cs = [p[1]["scores"][m] for p in pairs]
        delta = sum(cs) / len(cs) - sum(bs) / len(bs)
        lo, hi = paired_bootstrap_ci(bs, cs)
        binary = is_binary(bs + cs)
        p = mcnemar_exact(bs, cs) if binary else None
        significant = hi < 0 or (p is not None and p < mg["alpha"])
        improved = lo > 0 or (p is not None and p < mg["alpha"] and delta > 0)
        flips_down = [p_[1]["id"] for p_ in pairs if p_[0]["scores"][m] >= 0.5 > p_[1]["scores"][m]]
        flips_up = [p_[1]["id"] for p_ in pairs if p_[0]["scores"][m] < 0.5 <= p_[1]["scores"][m]]
        overall[m] = {"base": sum(bs) / len(bs), "cand": sum(cs) / len(cs), "delta": delta, "ci": [lo, hi],
                      "p_value": p, "flips_down": flips_down, "flips_up": flips_up}
        if delta < -mg["max_drop"] and significant:
            findings.append({"kind": "regression", "scope": "overall", "metric": m, "delta": delta,
                             "detail": f"{m} fell {abs(delta):.1%} (95% CI {lo:+.1%} to {hi:+.1%}"
                                       + (f", McNemar p={p:.3f}" if p is not None else "") + ")"})
        elif delta > 0 and improved:
            findings.append({"kind": "improvement", "scope": "overall", "metric": m, "delta": delta,
                             "detail": f"{m} rose {delta:.1%} (95% CI {lo:+.1%} to {hi:+.1%})"})

    # slices
    slices = {}
    tags = sorted({t for _, c in pairs for t in c["tags"]})
    for t in tags:
        sp = [(b, c) for b, c in pairs if t in c["tags"]]
        if len(sp) < g["min_slice_n"]:
            continue
        slices[t] = {"n": len(sp)}
        for m in metrics:
            mg = {**g, **metric_gates.get(m, {})}
            bs = [b["scores"][m] for b, _ in sp]
            cs = [c["scores"][m] for _, c in sp]
            delta = sum(cs) / len(cs) - sum(bs) / len(bs)
            down = sum(1 for x, y in zip(bs, cs) if x >= 0.5 > y)
            slices[t][m] = {"base": sum(bs) / len(bs), "cand": sum(cs) / len(cs), "delta": delta, "flips_down": down}
            if delta <= -mg["max_slice_drop"] and down >= mg["min_flips"]:
                findings.append({"kind": "regression", "scope": f"slice:{t}", "metric": m, "delta": delta,
                                 "detail": f"{m} on '{t}' fell {abs(delta):.1%} "
                                           f"({sum(bs)/len(bs):.0%} -> {sum(cs)/len(cs):.0%}, {down} cases newly failing, n={len(sp)})"})

    # performance budget
    bp, cp = base["perf"], cand["perf"]
    perf = {}
    for key, limit_key in (("latency_p95_ms", "max_latency_increase_pct"), ("tokens_per_case", "max_tokens_increase_pct")):
        bv, cv = bp.get(key) or 0, cp.get(key) or 0
        pct = (cv - bv) / bv * 100 if bv else 0.0
        perf[key] = {"base": bv, "cand": cv, "change_pct": pct}
        if pct > g[limit_key]:
            findings.append({"kind": "regression", "scope": "perf", "metric": key, "delta": pct,
                             "detail": f"{key} grew {pct:.0f}% ({bv:.0f} -> {cv:.0f}), budget is +{g[limit_key]}%"})
        elif pct < -10:
            findings.append({"kind": "improvement", "scope": "perf", "metric": key, "delta": pct,
                             "detail": f"{key} fell {abs(pct):.0f}% ({bv:.0f} -> {cv:.0f})"})

    regressions = [f for f in findings if f["kind"] == "regression"]
    return {
        "suite": cand["suite"], "base": {k: base[k] for k in ("prompt", "prompt_sha", "model", "created")},
        "cand": {k: cand[k] for k in ("prompt", "prompt_sha", "model", "created")}, "n_pairs": len(pairs),
        "gate": g, "overall": overall, "slices": slices, "perf": perf, "findings": findings,
        "verdict": "FAIL" if regressions else "PASS",
    }
