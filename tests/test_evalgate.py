import json
import re
import shutil
from pathlib import Path

import pytest

from evalgate import runner
from evalgate.cli import main as cli_main
from evalgate.compare import compare_runs
from evalgate.judge import cohen_kappa
from evalgate.metrics import Metric, parse_json
from evalgate.providers import CachedProvider, MockProvider, ProviderError, ResponseCache
from evalgate.stats import mcnemar_exact, paired_bootstrap_ci

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ticket_triage"


# ---------- metrics ----------

def test_parse_json_tolerates_fences_and_prose():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('Sure! Here it is: {"a": 2} hope that helps') == {"a": 2}
    assert parse_json("not json") is None


def test_field_match_handles_null_and_case():
    m = Metric({"name": "oid", "type": "field_match", "field": "order_id", "normalize": "none"}, EXAMPLE)
    assert m.score('{"order_id": null}', {"expected": {"order_id": None}}) == 1.0
    assert m.score('{"order_id": "ORD-123456"}', {"expected": {"order_id": None}}) == 0.0
    c = Metric({"name": "cat", "type": "field_match", "field": "category"}, EXAMPLE)
    assert c.score('{"category": "Refund "}', {"expected": {"category": "refund"}}) == 1.0


def test_schema_metric():
    m = Metric({"name": "s", "type": "json_schema", "schema": "schema.json"}, EXAMPLE)
    good = '{"category": "refund", "priority": "high", "order_id": "ORD-123456"}'
    bad = '{"category": "refund", "priority": "high", "order_id": "123456"}'
    assert m.score(good, {}) == 1.0
    assert m.score(bad, {}) == 0.0


# ---------- stats ----------

def test_mcnemar_exact_known_values():
    assert mcnemar_exact([1] * 10, [1] * 10) == 1.0
    # 8 cases got worse, 0 got better: p = 2 * 0.5^8
    assert mcnemar_exact([1] * 8 + [0] * 2, [0] * 8 + [0] * 2) == pytest.approx(2 * 0.5 ** 8)


def test_bootstrap_ci_brackets_true_difference():
    base = [1] * 50 + [0] * 50
    cand = [1] * 30 + [0] * 70
    lo, hi = paired_bootstrap_ci(base, cand)
    assert lo < -0.2 < hi < 0


def test_kappa():
    assert cohen_kappa([1, 0, 1, 0], [1, 0, 1, 0]) == 1.0
    assert cohen_kappa([1, 1, 0, 0], [0, 0, 1, 1]) == -1.0


# ---------- cache / replay ----------

def test_cache_then_replay(tmp_path):
    cache = ResponseCache(tmp_path / "c.jsonl")
    live = CachedProvider(MockProvider(responder=lambda p: p.upper()), cache)
    assert live.complete("hello").text == "HELLO"
    assert live.misses == 1
    replay = CachedProvider(MockProvider(responder=lambda p: "never called"), ResponseCache(tmp_path / "c.jsonl"), replay=True)
    out = replay.complete("hello")
    assert out.text == "HELLO" and out.cached
    with pytest.raises(ProviderError):
        replay.complete("something new")


# ---------- end to end with a mock model ----------

def _example_copy(tmp_path):
    dst = tmp_path / "ticket_triage"
    shutil.copytree(EXAMPLE, dst, ignore=shutil.ignore_patterns("cache", "runs"))
    return dst


def _oracle(cases, break_fn=None):
    """A fake model that answers from the labels, optionally breaking some cases."""
    by_ticket = {c["input"]["ticket"]: c for c in cases}

    def respond(prompt):
        case = max((c for t, c in by_ticket.items() if t in prompt), key=lambda c: len(c["input"]["ticket"]))
        exp = dict(case["expected"])
        if break_fn:
            exp = break_fn(case, exp)
        return json.dumps(exp)
    return respond


@pytest.fixture
def mock_models(monkeypatch):
    """Route 'v1' prompts to a perfect model and 'v2' prompts to one that misses safety signals."""
    cases = [json.loads(line) for line in (EXAMPLE / "data" / "tickets.jsonl").read_text().splitlines()]
    perfect = _oracle(cases)

    def miss_safety(case, exp):
        if "signal:safety" in case["tags"]:
            exp["priority"] = "normal"
        return exp
    flawed = _oracle(cases, miss_safety)

    def build(spec):
        return MockProvider(model=spec["model"], responder=lambda p: perfect(p) if "rules, in order" in p else flawed(p))
    monkeypatch.setattr(runner, "build_provider", build)
    return cases


def test_run_suite_perfect_model_scores_100(tmp_path, mock_models):
    d = _example_copy(tmp_path)
    res = runner.run_suite(d / "evalgate.yaml", quiet=True)
    assert res["n"] == 150
    assert all(v == 1.0 for v in res["summary"].values())


def test_gate_catches_slice_regression_hidden_in_average(tmp_path, mock_models):
    d = _example_copy(tmp_path)
    base = runner.run_suite(d / "evalgate.yaml", prompt="prompts/v1.txt", quiet=True)
    cand = runner.run_suite(d / "evalgate.yaml", prompt="prompts/v2.txt", quiet=True)
    cmp = compare_runs(base, cand, {"max_drop": 0.2, "max_slice_drop": 0.15, "min_slice_n": 5, "min_flips": 3})
    # overall priority only drops ~10%, under the loose 20% overall budget...
    assert not any(f["scope"] == "overall" and f["kind"] == "regression" for f in cmp["findings"])
    # ...but the safety slice collapses, so the gate fails
    assert cmp["verdict"] == "FAIL"
    assert any(f["scope"] == "slice:signal:safety" and f["metric"] == "priority" for f in cmp["findings"])


def test_identical_runs_pass(tmp_path, mock_models):
    d = _example_copy(tmp_path)
    base = runner.run_suite(d / "evalgate.yaml", quiet=True)
    cmp = compare_runs(base, json.loads(json.dumps(base)))
    assert cmp["verdict"] == "PASS"
    assert not cmp["findings"] or all(f["kind"] != "regression" for f in cmp["findings"])


def test_cli_gate_exit_code_and_replay(tmp_path, mock_models, monkeypatch):
    d = _example_copy(tmp_path)
    out = tmp_path / "runs"
    code = cli_main(["gate", str(d / "evalgate.yaml"), "--baseline", "prompts/v1.txt", "--candidate", "prompts/v2.txt",
                     "--out-dir", str(out)])
    assert code == 1
    assert (out / "report.html").exists() and "FAIL" in (out / "report.md").read_text(encoding="utf-8")
    # second time in replay mode: every response comes from the cache, same verdict
    code2 = cli_main(["gate", str(d / "evalgate.yaml"), "--baseline", "prompts/v1.txt", "--candidate", "prompts/v2.txt",
                      "--out-dir", str(out / "replay"), "--replay"])
    assert code2 == 1
    rep = json.loads((out / "replay" / "candidate.json").read_text(encoding="utf-8"))
    assert rep["perf"]["cache_misses"] == 0 and rep["perf"]["cache_hits"] == 150


def test_calibration_with_perfect_judge(tmp_path, monkeypatch):
    d = _example_copy(tmp_path)
    cases = [json.loads(line) for line in (d / "data" / "judge_calibration.jsonl").read_text().splitlines()]

    def judge_responder(prompt):
        resp = re.search(r"<response>\n(.*)\n</response>", prompt, re.DOTALL).group(1)
        ctx = re.search(r"<context>\n(.*)\n</context>", prompt, re.DOTALL).group(1)
        case = next(c for c in cases if c["response"] == resp and c["context"] == ctx)
        return json.dumps({k: "pass" if v else "fail" for k, v in case["labels"].items()})
    monkeypatch.setattr(runner, "build_provider", lambda spec: MockProvider(responder=judge_responder))
    rep = runner.run_calibration(d / "judge_calibration.yaml", quiet=True)
    assert rep["overall"]["kappa"] == 1.0
    assert rep["overall"]["defect_recall"] == 1.0
    assert set(rep["defect_types"]) == {"rude_tone", "dismissive", "off_policy_promise", "promised_date",
                                        "ignores_question", "invented_details"}


def test_per_criterion_judge_asks_once_per_criterion():
    from evalgate.judge import Judge
    seen = []

    def responder(prompt):
        seen.append(prompt)
        ids = re.findall(r'- "(\w+)":', prompt)
        return json.dumps({i: "pass" for i in ids})
    llm = MockProvider(responder=responder)
    j = Judge(llm, [{"id": "a", "description": "x"}, {"id": "b", "description": "y"}], mode="per_criterion")
    verdicts, _ = j.grade("ctx", "resp")
    assert verdicts == {"a": 1.0, "b": 1.0}
    assert len(seen) == 2 and all(len(re.findall(r'- "(\w+)":', p)) == 1 for p in seen)


def test_render_keeps_literal_json_braces():
    out = runner.render('Example: {"a": 1}\nTicket: {ticket}\n{unknown}', {"ticket": "hello"})
    assert out == 'Example: {"a": 1}\nTicket: hello\n{unknown}'
