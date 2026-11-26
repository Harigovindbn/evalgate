"""Markdown (for PR comments / CI summaries) and a standalone HTML report."""
from __future__ import annotations

import html
import math


def _pct(x):
    return "n/a" if x is None or math.isnan(x) else f"{x:.1%}"


def _signed(x):
    return "n/a" if x is None or math.isnan(x) else f"{x:+.1%}"


def _p(p):
    return "" if p is None else f"{p:.3f}"


def compare_markdown(cmp: dict, max_examples: int = 5, max_slices: int = 6) -> str:
    icon = "✅" if cmp["verdict"] == "PASS" else "❌"
    lines = [
        f"## {icon} evalgate: {cmp['verdict']} — `{cmp['suite']}`",
        "",
        (f"Baseline `{cmp['base']['prompt']}` ({cmp['base']['prompt_sha']}) vs candidate "
        f"`{cmp['cand']['prompt']}` ({cmp['cand']['prompt_sha']}) on `{cmp['cand']['model']}`, {cmp['n_pairs']} paired cases."),
        "",
    ]
    regs = [f for f in cmp["findings"] if f["kind"] == "regression"]
    imps = [f for f in cmp["findings"] if f["kind"] == "improvement"]
    if regs:
        top = [f for f in regs if not f["scope"].startswith("slice:")]
        sl = sorted([f for f in regs if f["scope"].startswith("slice:")], key=lambda f: f["delta"])
        shown = top + sl[:max_slices]
        lines += ["**Regressions**", ""] + [f"- `{f['scope']}` {f['detail']}" for f in shown]
        if len(sl) > max_slices:
            lines.append(f"- ...and {len(sl) - max_slices} more slice regressions (see the per-slice table)")
        lines.append("")
    if imps:
        lines += ["**Improvements**", ""] + [f"- `{f['scope']}` {f['detail']}" for f in imps] + [""]
    lines += ["| Metric | Baseline | Candidate | Change | 95% CI | p (McNemar) |", "|---|---:|---:|---:|---|---:|"]
    for m, o in cmp["overall"].items():
        p = "" if o["p_value"] is None else f"{o['p_value']:.3f}"
        lines.append(f"| {m} | {_pct(o['base'])} | {_pct(o['cand'])} | {_signed(o['delta'])} | "
                     f"{_signed(o['ci'][0])} to {_signed(o['ci'][1])} | {p} |")
    lines += ["", "| Performance | Baseline | Candidate | Change |", "|---|---:|---:|---:|"]
    for k, v in cmp["perf"].items():
        lines.append(f"| {k} | {v['base']:.0f} | {v['cand']:.0f} | {v['change_pct']:+.0f}% |")
    if cmp["slices"]:
        metrics = list(cmp["overall"].keys())
        lines += ["", "<details><summary>Per-slice results</summary>", "",
                  "| Slice | n | " + " | ".join(metrics) + " |", "|---|---:|" + "---:|" * len(metrics)]
        for t, s in cmp["slices"].items():
            cells = [f"{_pct(s[m]['base'])} → {_pct(s[m]['cand'])}" for m in metrics]
            lines.append(f"| {t} | {s['n']} | " + " | ".join(cells) + " |")
        lines += ["", "</details>"]
    worst = min(cmp["overall"].items(), key=lambda kv: kv[1]["delta"])
    if worst[1]["flips_down"]:
        ids = ", ".join(worst[1]["flips_down"][:max_examples])
        lines += ["", f"Cases that newly fail `{worst[0]}`: {ids}"]
    return "\n".join(lines) + "\n"


def calibration_markdown(rep: dict) -> str:
    o = rep["overall"]
    lines = [f"## Judge calibration — `{rep['judge_model']}` ({rep.get('judge_mode', 'checklist')}) on {rep['n']} labelled responses", "",
             (f"Agreement with labels **{_pct(o['agreement'])}**, Cohen's kappa **{o['kappa']:.2f}**, "
             f"defect recall **{_pct(o['defect_recall'])}**, false alarms **{_pct(o['false_alarm_rate'])}**."), "",
             "| Criterion | Agreement | Kappa | Defects caught | False alarms |", "|---|---:|---:|---:|---:|"]
    for cid, s in rep["per_criterion"].items():
        lines.append(f"| {cid} | {_pct(s['agreement'])} | {s['kappa']:.2f} | {_pct(s['defect_recall'])} ({s['defects']}) | {_pct(s['false_alarm_rate'])} |")
    if rep.get("defect_types"):
        lines += ["", "| Planted defect | n | Caught |", "|---|---:|---:|"]
        for k, v in rep["defect_types"].items():
            lines.append(f"| {k} | {v['n']} | {v['caught']} ({_pct(v['recall'])}) |")
    return "\n".join(lines) + "\n"


CSS = """body{font-family:Inter,Segoe UI,system-ui,sans-serif;margin:0;background:#f6f7f9;color:#14171f}
main{max-width:980px;margin:0 auto;padding:40px 24px}h1{font-size:28px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 10px}
.sub{color:#4a5160;margin-bottom:20px}.pill{display:inline-block;padding:4px 12px;border-radius:999px;font-weight:700;color:#fff}
.pass{background:#1f7a4d}.fail{background:#c2412d}.card{background:#fff;border:1px solid #e3e6ec;border-radius:12px;padding:18px 20px;margin:12px 0}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{padding:8px 10px;border-bottom:1px solid #eef0f3;text-align:right}
th:first-child,td:first-child{text-align:left}th{color:#6b7280;font-weight:600}.neg{color:#c2412d;font-weight:600}.posv{color:#1f7a4d;font-weight:600}
li{margin:6px 0}code{background:#eef0f3;padding:1px 5px;border-radius:4px}"""


def compare_html(cmp: dict, calibration: dict | None = None) -> str:
    e = html.escape
    v = cmp["verdict"]
    rows = "".join(
        f"<tr><td>{e(m)}</td><td>{_pct(o['base'])}</td><td>{_pct(o['cand'])}</td>"
        f"<td class='{'neg' if o['delta'] < 0 else 'posv' if o['delta'] > 0 else ''}'>{_signed(o['delta'])}</td>"
        f"<td>{_signed(o['ci'][0])} to {_signed(o['ci'][1])}</td><td>{_p(o['p_value'])}</td></tr>"
        for m, o in cmp["overall"].items())
    metrics = list(cmp["overall"].keys())
    srows = "".join(
        f"<tr><td>{e(t)}</td><td>{s['n']}</td>" + "".join(
            f"<td class='{'neg' if s[m]['delta'] <= -0.1 else ''}'>{_pct(s[m]['base'])} → {_pct(s[m]['cand'])}</td>" for m in metrics) + "</tr>"
        for t, s in cmp["slices"].items())
    finds = "".join(f"<li><b>{'Regression' if f['kind']=='regression' else 'Improvement'}</b> <code>{e(f['scope'])}</code> {e(f['detail'])}</li>"
                    for f in cmp["findings"]) or "<li>No significant changes.</li>"
    perf = "".join(f"<tr><td>{e(k)}</td><td>{p['base']:.0f}</td><td>{p['cand']:.0f}</td><td>{p['change_pct']:+.0f}%</td></tr>"
                   for k, p in cmp["perf"].items())
    cal = ""
    if calibration:
        o = calibration["overall"]
        crow = "".join(f"<tr><td>{e(c)}</td><td>{_pct(s['agreement'])}</td><td>{s['kappa']:.2f}</td><td>{_pct(s['defect_recall'])}</td><td>{_pct(s['false_alarm_rate'])}</td></tr>"
                       for c, s in calibration["per_criterion"].items())
        cal = (f"<h2>Can the judge be trusted?</h2><div class='card'><p>{e(calibration['judge_model'])} on {calibration['n']} labelled responses: "
               f"agreement {_pct(o['agreement'])}, kappa {o['kappa']:.2f}, defect recall {_pct(o['defect_recall'])}.</p>"
               f"<table><tr><th>Criterion</th><th>Agreement</th><th>Kappa</th><th>Defects caught</th><th>False alarms</th></tr>{crow}</table></div>")
    head = "<tr><th>Slice</th><th>n</th>" + "".join(f"<th>{e(m)}</th>" for m in metrics) + "</tr>"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>evalgate report — {e(cmp['suite'])}</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body><main>
<h1>evalgate · {e(cmp['suite'])} <span class="pill {'pass' if v=='PASS' else 'fail'}">{v}</span></h1>
<div class="sub">Baseline <code>{e(cmp['base']['prompt'])}</code> vs candidate <code>{e(cmp['cand']['prompt'])}</code> on <code>{e(cmp['cand']['model'])}</code>, {cmp['n_pairs']} paired cases.</div>
<div class="card"><ul>{finds}</ul></div>
<h2>Overall</h2><div class="card"><table><tr><th>Metric</th><th>Baseline</th><th>Candidate</th><th>Change</th><th>95% CI</th><th>p</th></tr>{rows}</table></div>
<h2>By slice</h2><div class="card"><table>{head}{srows}</table></div>
<h2>Performance</h2><div class="card"><table><tr><th>Measure</th><th>Baseline</th><th>Candidate</th><th>Change</th></tr>{perf}</table></div>
{cal}</main></body></html>"""
