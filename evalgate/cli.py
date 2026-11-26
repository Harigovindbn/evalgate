"""Command line: `evalgate run | compare | calibrate | gate`."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .compare import compare_runs
from .report import calibration_markdown, compare_html, compare_markdown
from .runner import load_suite, run_calibration, run_suite


def _write(path, text):
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text, encoding="utf-8")


def _dump(obj, path):
    _write(path, json.dumps(obj, indent=2, ensure_ascii=False))


def _gate_cfg(suite_path):
    if not suite_path:
        return {}, {}
    s = load_suite(suite_path)
    mg = {m["name"]: {k: m[k] for k in ("max_drop", "max_slice_drop", "min_flips") if k in m}
          for m in s.get("metrics", [])}
    return s.get("gate", {}), mg


def _summary(text: str):
    """Append to the GitHub Actions job summary when running in CI."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")


def cmd_run(a):
    res = run_suite(a.suite, prompt=a.prompt, replay=a.replay, limit=a.limit, model=a.model)
    _dump(res, a.out)
    print(json.dumps({"suite": res["suite"], "prompt": res["prompt"], "n": res["n"],
                      "summary": {k: round(v, 4) for k, v in res["summary"].items()},
                      "latency_p95_ms": round(res["perf"]["latency_p95_ms"], 1)}, indent=2))


def cmd_compare(a):
    base = json.loads(Path(a.baseline).read_text(encoding="utf-8"))
    cand = json.loads(Path(a.candidate).read_text(encoding="utf-8"))
    gate, mg = _gate_cfg(a.suite)
    cmp = compare_runs(base, cand, gate, mg)
    cal = json.loads(Path(a.calibration).read_text(encoding="utf-8")) if a.calibration else None
    md = compare_markdown(cmp) + ("\n" + calibration_markdown(cal) if cal else "")
    _write(a.md, md)
    _write(a.html, compare_html(cmp, cal))
    _dump(cmp, a.out)
    _summary(md)
    print(md)
    return 1 if cmp["verdict"] == "FAIL" and not a.no_fail else 0


def cmd_calibrate(a):
    rep = run_calibration(a.suite, replay=a.replay, limit=a.limit, mode=a.mode)
    _dump(rep, a.out)
    md = calibration_markdown(rep)
    _summary(md)
    print(md)
    if a.min_kappa is not None and rep["overall"]["kappa"] < a.min_kappa:
        print(f"Judge kappa {rep['overall']['kappa']:.2f} is below the required {a.min_kappa}", file=sys.stderr)
        return 1
    return 0


def cmd_gate(a):
    """Run baseline and candidate prompts on the same suite and compare."""
    out = Path(a.out_dir)
    base = run_suite(a.suite, prompt=a.baseline, replay=a.replay, limit=a.limit)
    cand = run_suite(a.suite, prompt=a.candidate, replay=a.replay, limit=a.limit)
    _dump(base, out / "baseline.json")
    _dump(cand, out / "candidate.json")
    gate, mg = _gate_cfg(a.suite)
    cmp = compare_runs(base, cand, gate, mg)
    cal = json.loads(Path(a.calibration).read_text(encoding="utf-8")) if a.calibration else None
    md = compare_markdown(cmp) + ("\n" + calibration_markdown(cal) if cal else "")
    _write(out / "report.md", md)
    _write(out / "report.html", compare_html(cmp, cal))
    _dump(cmp, out / "comparison.json")
    _summary(md)
    print(md)
    return 1 if cmp["verdict"] == "FAIL" and not a.no_fail else 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="evalgate", description="Catch LLM prompt and model regressions before they ship.")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run a suite once")
    r.add_argument("suite")
    r.add_argument("--prompt")
    r.add_argument("--model")
    r.add_argument("--replay", action="store_true", help="use cached responses only (CI)")
    r.add_argument("--limit", type=int)
    r.add_argument("--out", default="runs/run.json")
    r.set_defaults(fn=cmd_run)

    c = sub.add_parser("compare", help="compare two run files")
    c.add_argument("baseline")
    c.add_argument("candidate")
    c.add_argument("--suite", help="suite file, for its gate settings")
    c.add_argument("--calibration", help="judge calibration json to include")
    c.add_argument("--md")
    c.add_argument("--html")
    c.add_argument("--out")
    c.add_argument("--no-fail", action="store_true", help="always exit 0")
    c.set_defaults(fn=cmd_compare)

    k = sub.add_parser("calibrate", help="measure judge agreement with labelled data")
    k.add_argument("suite")
    k.add_argument("--replay", action="store_true")
    k.add_argument("--limit", type=int)
    k.add_argument("--min-kappa", type=float)
    k.add_argument("--mode", choices=["checklist", "per_criterion"], help="override the suite's judge mode")
    k.add_argument("--out", default="runs/calibration.json")
    k.set_defaults(fn=cmd_calibrate)

    g = sub.add_parser("gate", help="run baseline + candidate prompts and compare (CI entry point)")
    g.add_argument("suite")
    g.add_argument("--baseline", required=True)
    g.add_argument("--candidate", required=True)
    g.add_argument("--replay", action="store_true")
    g.add_argument("--limit", type=int)
    g.add_argument("--calibration")
    g.add_argument("--out-dir", default="runs")
    g.add_argument("--no-fail", action="store_true")
    g.set_defaults(fn=cmd_gate)

    a = p.parse_args(argv)
    return a.fn(a) or 0


if __name__ == "__main__":
    sys.exit(main())
