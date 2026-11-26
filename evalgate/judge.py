"""LLM-as-judge with a rubric, plus calibration against labelled data.

A judge is only useful if you know how often it agrees with a human. The
`calibrate` step scores the judge on cases whose correct verdict is known and
reports agreement, Cohen's kappa and how many real defects it misses.
"""
from __future__ import annotations

from dataclasses import dataclass

from .metrics import parse_json

JUDGE_SYSTEM = (
    "You are a strict quality reviewer. You grade one response against a checklist. "
    "Judge each item independently. Answer only with JSON."
)

JUDGE_TEMPLATE = """Context given to the assistant:
<context>
{context}
</context>

Assistant response to grade:
<response>
{response}
</response>

Checklist. For each item answer "pass" if the response satisfies it, otherwise "fail".
{criteria}

Return JSON exactly like: {example}"""


@dataclass
class Criterion:
    id: str
    description: str


class Judge:
    """mode="checklist": one call grades every criterion (cheap).
    mode="per_criterion": one call per criterion (more calls, but small models
    tend to give one overall verdict when asked about several things at once)."""

    def __init__(self, provider, criteria: list[dict], mode: str = "checklist"):
        self.provider = provider
        self.criteria = [Criterion(c["id"], c["description"]) for c in criteria]
        if mode not in ("checklist", "per_criterion"):
            raise ValueError(f"unknown judge mode: {mode}")
        self.mode = mode

    def prompt(self, context: str, response: str, criteria: list[Criterion] | None = None) -> str:
        criteria = criteria or self.criteria
        crit = "\n".join(f'- "{c.id}": {c.description}' for c in criteria)
        example = "{" + ", ".join(f'"{c.id}": "pass"' for c in criteria) + "}"
        return JUDGE_TEMPLATE.format(context=context, response=response, criteria=crit, example=example)

    def _ask(self, context, response, criteria):
        comp = self.provider.complete(self.prompt(context, response, criteria), system=JUDGE_SYSTEM, json_mode=True)
        obj = parse_json(comp.text) or {}
        out = {}
        for c in criteria:
            v = str(obj.get(c.id, "")).strip().lower()
            out[c.id] = 1.0 if v in ("pass", "true", "yes", "1") else 0.0
        return out, comp

    def grade(self, context: str, response: str):
        if self.mode == "checklist":
            return self._ask(context, response, self.criteria)
        verdicts, last = {}, None
        for c in self.criteria:
            v, last = self._ask(context, response, [c])
            verdicts.update(v)
        return verdicts, last


def cohen_kappa(a: list[int], b: list[int]) -> float:
    n = len(a)
    if n == 0:
        return float("nan")
    po = sum(1 for x, y in zip(a, b) if x == y) / n
    pa1, pb1 = sum(a) / n, sum(b) / n
    pe = pa1 * pb1 + (1 - pa1) * (1 - pb1)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def calibration_report(cases: list[dict], verdicts: list[dict], criteria_ids: list[str]) -> dict:
    """Compare judge verdicts with human labels (1 = pass, 0 = fail).

    Defect recall: of the responses a human marked as failing, how many the
    judge also failed. False alarm rate: passing responses the judge failed.
    """
    out = {"per_criterion": {}, "overall": {}}
    all_h, all_j = [], []
    for cid in criteria_ids:
        h = [int(c["labels"][cid]) for c in cases]
        j = [int(v[cid]) for v in verdicts]
        all_h += h
        all_j += j
        out["per_criterion"][cid] = _stats(h, j)
    out["overall"] = _stats(all_h, all_j)
    return out


def _stats(h: list[int], j: list[int]) -> dict:
    n = len(h)
    agree = sum(1 for x, y in zip(h, j) if x == y)
    fails = [i for i, x in enumerate(h) if x == 0]
    passes = [i for i, x in enumerate(h) if x == 1]
    caught = sum(1 for i in fails if j[i] == 0)
    false_alarm = sum(1 for i in passes if j[i] == 0)
    return {
        "n": n,
        "agreement": agree / n if n else float("nan"),
        "kappa": cohen_kappa(h, j),
        "defects": len(fails),
        "defect_recall": caught / len(fails) if fails else float("nan"),
        "false_alarm_rate": false_alarm / len(passes) if passes else float("nan"),
    }
