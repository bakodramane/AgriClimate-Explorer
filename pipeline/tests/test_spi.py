"""SPI tests with known answers (synthetic samples; expected values from distribution theory)."""

import math

import numpy as np
import pytest

stats = pytest.importorskip("scipy.stats")

from pipeline.transforms import spi  # noqa: E402


def test_thom_recovers_parameters_on_large_sample():
    x = np.random.default_rng(1).gamma(4.0, 25.0, size=200_000)
    shape, scale = spi.thom_gamma(x)
    assert shape == pytest.approx(4.0, rel=0.02)
    assert scale == pytest.approx(25.0, rel=0.02)


def test_thom_close_to_exact_mle():
    x = np.random.default_rng(2).gamma(2.5, 40.0, size=30)
    shape, scale = spi.thom_gamma(x)
    a_mle, _, s_mle = stats.gamma.fit(x, floc=0)
    assert shape == pytest.approx(a_mle, rel=0.02)   # Thom's approximation error is small
    assert scale == pytest.approx(s_mle, rel=0.02)


def test_spi_is_standard_normal_quantile_of_gamma_cdf():
    x = list(np.random.default_rng(3).gamma(6.0, 50.0, size=30))
    f = spi.fit(x)
    assert f.accepted, f.reason
    median = stats.gamma.ppf(0.5, f.shape, scale=f.scale)
    z, bounded = spi.spi(median, f)
    assert z == pytest.approx(0.0, abs=1e-9) and not bounded
    q84 = stats.gamma.ppf(stats.norm.cdf(1.0), f.shape, scale=f.scale)
    assert spi.spi(q84, f)[0] == pytest.approx(1.0, abs=1e-9)


def test_monotonic_and_bounded():
    f = spi.fit(list(np.random.default_rng(4).gamma(5.0, 30.0, size=30)))
    zs = [spi.spi(v, f)[0] for v in (10, 50, 100, 150, 300)]
    assert zs == sorted(zs)
    z, bounded = spi.spi(1e6, f)
    assert bounded and z == pytest.approx(stats.norm.ppf(0.999))


def test_zero_handling_mixed_distribution():
    rng = np.random.default_rng(5)
    x = list(rng.gamma(2.0, 10.0, size=27)) + [0.0, 0.0, 0.0]
    f = spi.fit(x, max_zero_share=0.2)
    assert f.accepted and f.zero_share == pytest.approx(0.1)
    z0, _ = spi.spi(0.0, f)
    assert z0 == pytest.approx(stats.norm.ppf(0.1))         # H(0) = q
    many_zeros = list(rng.gamma(2.0, 10.0, size=20)) + [0.0] * 10
    rejected = spi.fit(many_zeros, max_zero_share=0.2)
    assert not rejected.accepted and "zero share" in rejected.reason


def test_insufficient_years_and_degenerate_series_rejected():
    assert not spi.fit([100.0] * 26 + [None] * 4).accepted
    assert not spi.fit([100.0] * 30).accepted                # zero dispersion
    f = spi.fit([100.0] * 30)
    assert spi.spi(120.0, f) == (None, False)


def test_goodness_of_fit_rejects_non_gamma_sample():
    rng = np.random.default_rng(6)
    bimodal = list(np.concatenate([rng.normal(10, 0.5, 15), rng.normal(400, 5, 15)]))
    f = spi.fit(bimodal)
    assert not f.accepted and f.ad_pvalue is not None and f.ad_pvalue < 0.05


def test_fit_is_deterministic():
    x = list(np.random.default_rng(7).gamma(3.0, 20.0, size=30))
    assert spi.fit(x).ad_pvalue == spi.fit(x).ad_pvalue
    assert not math.isnan(spi.fit(x).ad_statistic)


def test_mle_crosscheck_small_for_gamma_data():
    rng = np.random.default_rng(8)
    base = list(rng.gamma(5.0, 60.0, size=30))
    f = spi.fit(base)
    d = spi.mle_crosscheck(base + list(rng.gamma(5.0, 60.0, size=15)), base, f)
    assert d is not None and d < 0.05
