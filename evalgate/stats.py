"""Paired statistics for comparing two runs on the same cases.

A 2-point drop on 120 cases can easily be noise. Before failing a build we
ask: is the change bigger than chance? Two tools, both on paired data:

* paired bootstrap confidence interval for the mean difference, and
* McNemar's exact test for binary (pass/fail) metrics.
"""
from __future__ import annotations

import math
import random


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


def percentile(xs, q):
    if not xs:
        return float("nan")
    s = sorted(xs)
    k = (len(s) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return s[int(k)] if f == c else s[f] + (s[c] - s[f]) * (k - f)


def paired_bootstrap_ci(base: list[float], cand: list[float], iters: int = 2000, alpha: float = 0.05, seed: int = 13):
    """CI for mean(cand - base) by resampling cases with replacement."""
    assert len(base) == len(cand)
    n = len(base)
    if n == 0:
        return (float("nan"), float("nan"))
    diffs = [c - b for b, c in zip(base, cand)]
    rng = random.Random(seed)
    means = []
    for _ in range(iters):
        means.append(sum(diffs[rng.randrange(n)] for _ in range(n)) / n)
    return percentile(means, alpha / 2), percentile(means, 1 - alpha / 2)


def mcnemar_exact(base: list[float], cand: list[float]) -> float:
    """Two-sided exact McNemar p-value for paired binary outcomes."""
    b = sum(1 for x, y in zip(base, cand) if x >= 0.5 and y < 0.5)  # got worse
    c = sum(1 for x, y in zip(base, cand) if x < 0.5 and y >= 0.5)  # got better
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return min(1.0, 2 * tail)


def is_binary(xs) -> bool:
    return all(x in (0, 0.0, 1, 1.0) for x in xs)
