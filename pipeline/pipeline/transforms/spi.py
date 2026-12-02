"""Standardized Precipitation Index (SPI) for accumulated precipitation series.

Method (McKee, Doesken & Kleist 1993; Edwards & McKee 1997; WMO-No. 1090, 2012):
  1. calibration sample = accumulated totals for the baseline years (1991–2020), one value per year for a
     fixed accumulation window (e.g. calendar year, June–September, or a crop season);
  2. q = share of zero totals; a two-parameter gamma distribution (location 0) is fitted to the positive
     totals by maximum likelihood using Thom's (1958) approximation:
        A = ln(mean(x)) - mean(ln x),  shape = (1 + sqrt(1 + 4A/3)) / (4A),  scale = mean(x) / shape;
  3. mixed cumulative probability H(x) = q + (1 - q) * G(x; shape, scale);
  4. SPI = inverse standard normal of H(x). Probabilities are bounded to [0.001, 0.999], so |SPI| <= 3.09;
     bounded values are flagged.
Rejection rules (recorded, never silently ignored):
  * fewer than `min_years` valid baseline values;
  * more than `max_zero_share` zero totals (the index is not meaningful in very dry windows);
  * goodness of fit: Anderson–Darling statistic with a parametric-bootstrap p-value (fixed seed); the fit
    is rejected when p < `alpha`.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np

P_MIN, P_MAX = 0.001, 0.999


@dataclass
class GammaFit:
    n: int
    zero_share: float
    shape: float | None
    scale: float | None
    ad_statistic: float | None
    ad_pvalue: float | None
    accepted: bool
    reason: str

    def to_dict(self) -> dict:
        return asdict(self)


def thom_gamma(x: np.ndarray) -> tuple[float, float]:
    """Thom (1958) maximum-likelihood approximation for a two-parameter gamma (positive values)."""
    x = np.asarray(x, dtype="float64")
    if x.size < 2 or np.any(x <= 0):
        raise ValueError("Thom estimator needs at least two strictly positive values")
    mean = float(x.mean())
    a = math.log(mean) - float(np.log(x).mean())
    if a <= 0:  # all values identical (A = 0): distribution degenerate
        raise ValueError("zero dispersion")
    shape = (1 + math.sqrt(1 + 4 * a / 3)) / (4 * a)
    return shape, mean / shape


def _ad_statistic(x_sorted: np.ndarray, shape: float, scale: float) -> float:
    from scipy import stats

    n = x_sorted.size
    cdf = np.clip(stats.gamma.cdf(x_sorted, shape, scale=scale), 1e-12, 1 - 1e-12)
    i = np.arange(1, n + 1)
    return float(-n - np.sum((2 * i - 1) * (np.log(cdf) + np.log(1 - cdf[::-1]))) / n)


def fit(baseline: list[float | None], *, min_years: int = 27, max_zero_share: float = 0.2,
        alpha: float = 0.05, n_boot: int = 499, seed: int = 20261202) -> GammaFit:
    vals = np.array([v for v in baseline if v is not None and not math.isnan(v)], dtype="float64")
    n = int(vals.size)
    if n < min_years:
        return GammaFit(n, 0.0, None, None, None, None, False, f"only {n} valid baseline years (< {min_years})")
    if np.any(vals < 0):
        return GammaFit(n, 0.0, None, None, None, None, False, "negative totals")
    zeros = int((vals == 0).sum())
    q = zeros / n
    if q > max_zero_share:
        return GammaFit(n, q, None, None, None, None, False, f"zero share {q:.2f} > {max_zero_share}")
    pos = np.sort(vals[vals > 0])
    try:
        shape, scale = thom_gamma(pos)
    except ValueError as exc:
        return GammaFit(n, q, None, None, None, None, False, str(exc))
    ad = _ad_statistic(pos, shape, scale)
    rng = np.random.default_rng(seed)
    exceed = 0
    for _ in range(n_boot):
        sim = np.sort(rng.gamma(shape, scale, size=pos.size))
        try:
            s_shape, s_scale = thom_gamma(sim)
        except ValueError:
            continue
        if _ad_statistic(sim, s_shape, s_scale) >= ad:
            exceed += 1
    p = (exceed + 1) / (n_boot + 1)
    ok = p >= alpha
    return GammaFit(n, q, shape, scale, ad, p, ok, "accepted" if ok else f"gamma rejected (AD p = {p:.3f} < {alpha})")


def spi(value: float | None, f: GammaFit) -> tuple[float | None, bool]:
    """SPI for one accumulated total; returns (value, bounded_flag)."""
    from scipy import stats

    if value is None or math.isnan(value) or not f.accepted or value < 0:
        return None, False
    g = 0.0 if value == 0 else float(stats.gamma.cdf(value, f.shape, scale=f.scale))
    h = f.zero_share + (1 - f.zero_share) * g
    bounded = h < P_MIN or h > P_MAX
    h = min(max(h, P_MIN), P_MAX)
    return float(stats.norm.ppf(h)), bounded


def mle_crosscheck(totals: list[float | None], baseline: list[float | None], f: GammaFit) -> float | None:
    """Largest |SPI difference| when the gamma is fitted by SciPy's exact maximum likelihood instead of
    Thom's approximation (independent estimator; same mixed-distribution transform)."""
    from scipy import stats

    if not f.accepted:
        return None
    pos = np.array([v for v in baseline if v is not None and not math.isnan(v) and v > 0], dtype="float64")
    shape, _, scale = stats.gamma.fit(pos, floc=0)
    alt = GammaFit(f.n, f.zero_share, float(shape), float(scale), None, None, True, "mle")
    diffs = [abs(spi(v, f)[0] - spi(v, alt)[0]) for v in totals if v is not None and spi(v, f)[0] is not None]
    return max(diffs) if diffs else None
