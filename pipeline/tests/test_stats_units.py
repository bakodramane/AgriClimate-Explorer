import math

import pytest

from pipeline.transforms import stats, units


def test_safe_ratio_zero_and_missing_denominator():
    assert stats.safe_ratio(10, 0) is None
    assert stats.safe_ratio(None, 5) is None
    assert stats.safe_ratio(10, None) is None
    assert stats.safe_ratio(10, 4) == 2.5
    assert stats.safe_ratio(10, 4, factor=0.001) == pytest.approx(0.0025)


def test_ratio_of_sums_not_mean_of_ratios():
    # country A: 100 t on 10 ha (10 t/ha); B: 1 t on 1 ha (1 t/ha)
    value, n = stats.ratio_of_sums([(100, 10), (1, 1), (None, 3), (5, None)])
    assert n == 2
    assert value == pytest.approx(101 / 11)
    assert value != pytest.approx((10 + 1) / 2)


def test_change_rules():
    assert stats.change(100, 150, "percent") == pytest.approx(50)
    assert stats.change(0, 5, "percent") is None          # zero start: no % change
    assert stats.change(-0.4, 0.6, "percent") is None     # negative start (anomaly): no % change
    assert stats.change(-0.4, 0.6, "absolute") == pytest.approx(1.0)
    assert stats.change(12.5, 14.0, "percentage_point") == pytest.approx(1.5)
    assert stats.change(None, 1, "absolute") is None
    with pytest.raises(ValueError):
        stats.change(1, 2, "ratio")


def test_quantile_and_breaks():
    vals = list(range(1, 101))
    assert stats.quantile(vals, 0.5) == pytest.approx(50.5)
    b = stats.sequential_breaks([float(v) for v in vals], classes=4)
    assert b == sorted(b) and len(b) == 3
    d = stats.diverging_breaks([-2.0, -1.0, 0.0, 0.5, 1.0, 3.0])
    assert len(d) == 6 and 0.0 not in d          # neutral class straddles zero
    assert d == sorted(d)
    assert d[0] == -d[-1]
    assert d[2] == pytest.approx(-d[-1] / 5)


def test_nice_round():
    assert stats.nice_round(12345) == 12000
    assert stats.nice_round(0.0123) == pytest.approx(0.012)
    assert stats.nice_round(0) == 0


def test_correlations():
    xs = [1, 2, 3, 4, 5]
    assert stats.pearson(xs, [2, 4, 6, 8, 10]) == pytest.approx(1)
    assert stats.spearman(xs, [1, 4, 9, 16, 100]) == pytest.approx(1)
    assert stats.pearson(xs, [3, 3, 3, 3, 3]) is None   # zero variance
    assert stats.pearson([1, 2], [1, 2]) is None         # too few pairs
    r = stats.spearman([1, 2, 2, 3], [4, 3, 3, 1])
    assert r is not None and r < 0 and not math.isnan(r)


def test_unit_dictionary():
    assert units.factor("kg/ha", "t/ha") == 0.001
    assert units.factor("1000 ha", "ha") == 1000.0
    assert units.convert(1660.2, "kg/ha", "t/ha") == pytest.approx(1.6602)
    assert units.convert(None, "kg/ha", "t/ha") is None
    with pytest.raises(units.UnitError):
        units.factor("hg/ha", "t/ha")   # never assume an unverified unit
