"""Small, explicitly tested statistical helpers shared by the pipeline and validation.

The frontend re-implements the same rules in TypeScript (frontend/src/utils/stats.ts) and both
are tested against the same expectations.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence


def safe_ratio(numerator: float | None, denominator: float | None, factor: float = 1.0) -> float | None:
    """Ratio with explicit missing/zero-denominator handling: returns None, never 0 or inf."""
    if numerator is None or denominator is None:
        return None
    if denominator == 0 or math.isnan(denominator) or math.isnan(numerator):
        return None
    return numerator / denominator * factor


def ratio_of_sums(pairs: Iterable[tuple[float | None, float | None]]) -> tuple[float | None, int]:
    """Aggregate ratio (e.g. regional yield) = sum(num) / sum(den) over complete pairs only."""
    num = den = 0.0
    n = 0
    for a, b in pairs:
        if a is None or b is None:
            continue
        num += a
        den += b
        n += 1
    return safe_ratio(num, den) if n else None, n


def change(start: float | None, end: float | None, rule: str) -> float | None:
    """Change over an interval following the indicator's declared rule.

    percent: 100*(end-start)/start, only for a strictly positive start value;
    percentage_point / absolute: end - start.
    """
    if start is None or end is None:
        return None
    if rule == "percent":
        if start <= 0:
            return None
        return 100.0 * (end - start) / start
    if rule in ("percentage_point", "absolute"):
        return end - start
    raise ValueError(f"unknown change rule {rule!r}")


def quantile(sorted_values: Sequence[float], q: float) -> float:
    """Linear-interpolation quantile (type 7, as numpy's default)."""
    if not sorted_values:
        raise ValueError("empty sequence")
    pos = (len(sorted_values) - 1) * q
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_values[lo]
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def nice_round(x: float, sig: int = 2) -> float:
    if x == 0 or not math.isfinite(x):
        return x
    mag = math.floor(math.log10(abs(x)))
    factor = 10 ** (sig - 1 - mag)
    return round(x * factor) / factor


def sequential_breaks(values: Sequence[float], classes: int = 7) -> list[float]:
    """Dataset-wide quantile breaks, rounded to 2 significant figures and de-duplicated."""
    vals = sorted(v for v in values if v is not None and math.isfinite(v))
    if len(vals) < classes:
        return sorted({nice_round(v) for v in vals})
    out: list[float] = []
    for i in range(1, classes):
        b = nice_round(quantile(vals, i / classes))
        if not out or b > out[-1]:
            out.append(b)
    return out


def diverging_breaks(values: Sequence[float], arm_classes: int = 3) -> list[float]:
    """Symmetric breaks with a neutral class straddling zero, scaled to the 98th percentile of |value|.

    With arm_classes=3 and m = nice(p98(|v|)) the breaks are +-m/5, +-3m/5, +-m, giving seven classes:
    three cool, one neutral (-m/5, m/5) and three warm. Values beyond +-m fall into the end classes and
    keep their raw value in tooltips and tables.
    """
    vals = sorted(abs(v) for v in values if v is not None and math.isfinite(v))
    if not vals:
        return [0.0]
    m = nice_round(quantile(vals, 0.98), 1) or 1.0
    step = 2 * m / (2 * arm_classes - 1)
    pos = [round(step / 2 + step * i, 10) for i in range(arm_classes)]
    return [-p for p in reversed(pos)] + pos


def pearson(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    n = len(xs)
    if n != len(ys) or n < 3:
        return None
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / math.sqrt(sxx * syy)


def _ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    if len(xs) != len(ys) or len(xs) < 3:
        return None
    return pearson(_ranks(xs), _ranks(ys))
