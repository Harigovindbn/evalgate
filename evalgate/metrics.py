"""Deterministic metrics. Each returns a score in [0, 1] for one case.

Metrics are declared in the suite YAML, e.g.

    metrics:
      - {name: valid_json, type: json_valid}
      - {name: category, type: field_match, field: category}
      - {name: schema, type: json_schema, schema: schema.json}
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import jsonschema


def parse_json(text: str):
    """Parse a model answer as JSON, tolerating code fences and leading prose."""
    if text is None:
        return None
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.IGNORECASE)
    try:
        return json.loads(t)
    except (json.JSONDecodeError, TypeError):
        pass
    m = re.search(r"\{.*\}", t, flags=re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
    return None


def _norm(v, mode: str):
    if v is None:
        return None
    s = str(v).strip()
    if mode == "lower":
        return s.lower()
    if mode == "alnum":
        return re.sub(r"[^a-z0-9]", "", s.lower())
    return s


class Metric:
    def __init__(self, spec: dict, base_dir: Path):
        self.spec = spec
        self.name = spec["name"]
        self.type = spec["type"]
        self.base_dir = base_dir
        # gate settings used by compare.py
        self.higher_is_better = spec.get("higher_is_better", True)
        self.max_drop = spec.get("max_drop")  # absolute drop allowed overall
        self.max_slice_drop = spec.get("max_slice_drop")
        if self.type == "json_schema":
            self.schema = json.loads((base_dir / spec["schema"]).read_text(encoding="utf-8"))

    def score(self, output: str, case: dict) -> float:
        t = self.type
        expected = case.get("expected", {})
        if t == "json_valid":
            return 1.0 if isinstance(parse_json(output), dict) else 0.0
        if t == "json_schema":
            obj = parse_json(output)
            if not isinstance(obj, dict):
                return 0.0
            try:
                jsonschema.validate(obj, self.schema)
                return 1.0
            except jsonschema.ValidationError:
                return 0.0
        if t == "field_match":
            obj = parse_json(output)
            field = self.spec["field"]
            mode = self.spec.get("normalize", "lower")
            want = expected.get(field)
            got = obj.get(field) if isinstance(obj, dict) else None
            if want is None:  # expected null / absent
                return 1.0 if got in (None, "", "null", "none", "None") else 0.0
            return 1.0 if _norm(got, mode) == _norm(want, mode) else 0.0
        if t == "exact_match":
            return 1.0 if _norm(output, self.spec.get("normalize", "lower")) == _norm(expected.get("text"), self.spec.get("normalize", "lower")) else 0.0
        if t == "contains":
            needles = self.spec.get("values") or expected.get(self.spec.get("field", "must_contain"), [])
            low = (output or "").lower()
            return 1.0 if all(str(n).lower() in low for n in needles) else 0.0
        if t == "not_contains":
            needles = self.spec.get("values", [])
            low = (output or "").lower()
            return 0.0 if any(str(n).lower() in low for n in needles) else 1.0
        if t == "regex":
            return 1.0 if re.search(self.spec["pattern"], output or "", flags=re.IGNORECASE) else 0.0
        if t == "max_words":
            return 1.0 if len((output or "").split()) <= int(self.spec["limit"]) else 0.0
        raise ValueError(f"unknown metric type: {t}")


def build_metrics(specs: list[dict], base_dir: Path) -> list[Metric]:
    return [Metric(s, base_dir) for s in specs if s["type"] != "judge"]
