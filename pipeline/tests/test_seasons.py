"""Crop-season derivation tests on hand-made calendar records (shapes follow the FAO Crop Calendar API)."""

import pytest

from pipeline.transforms.seasons import derive_season, season_total, window


def rec(crop_id, aez, sessions):
    return {"crop": {"id": crop_id, "name": "x"}, "aez": {"id": aez, "name": aez},
            "sessions": [{"early_sowing": {"month": str(a), "day": "1"}, "late_harvest": {"month": str(b), "day": "30"},
                          "all_year": "no"} for a, b in sessions]}


def test_window_wraps_year_end():
    assert window(11, 3) == [11, 12, 1, 2, 3]
    assert window(6, 6) == [6]
    with pytest.raises(ValueError):
        window(0, 5)


def test_majority_rule_matches_niger_sorghum_example():
    # Niger sorghum (FAO Crop Calendar, 2026-12-02): Jul–Nov, Jun–Nov, May–Dec across three AEZs.
    recs = [rec("0325", "002", [(7, 11)]), rec("0325", "003", [(6, 11)]), rec("0325", "004", [(5, 12)])]
    s, why = derive_season(recs, "sorghum", {"0325"})
    assert why == "ok" and s.months == [6, 7, 8, 9, 10, 11] and not s.crosses_year and s.aez_count == 3


def test_cross_year_season_and_harvest_year_assignment():
    # Three AEZs: Nov–Mar is common to all; Oct and Apr appear in only one of three (< half).
    recs = [rec("0338", "a", [(11, 4)]), rec("0338", "b", [(10, 3)]), rec("0338", "c", [(11, 3)])]
    s, _ = derive_season(recs, "maize", {"0338"})
    assert s.crosses_year and s.start_month == 11 and s.end_month == 3
    monthly = {(2019, m): 10.0 for m in range(1, 13)} | {(2020, m): 20.0 for m in range(1, 13)}
    # Season ending March 2020 = Nov–Dec 2019 (10 + 10) + Jan–Mar 2020 (3 x 20)
    assert season_total(monthly, s, 2020) == pytest.approx(80.0)
    monthly[(2019, 12)] = None
    assert season_total(monthly, s, 2020) is None          # never filled


def test_bimodal_keeps_main_season_and_reports_secondary():
    recs = [rec("0338", "a", [(3, 5), (10, 11)]), rec("0338", "b", [(3, 6), (10, 12)]), rec("0338", "c", [(4, 6)])]
    s, _ = derive_season(recs, "maize", {"0338"})
    assert s.months == [3, 4, 5, 6] or s.months == [4, 5, 6]
    assert s.secondary_runs and s.secondary_runs[0][0] == 10


def test_unmatched_crop_ids_and_all_year_ignored():
    recs = [rec("0009", "a", [(6, 10)])]
    assert derive_season(recs, "maize", {"0338"})[0] is None
    allyear = [{"crop": {"id": "0338"}, "aez": {"id": "a"}, "sessions": [{"all_year": "yes"}]}]
    assert derive_season(allyear, "maize", {"0338"})[0] is None


def test_half_counts_at_threshold():
    recs = [rec("0338", "a", [(11, 4)]), rec("0338", "b", [(10, 3)])]
    s, _ = derive_season(recs, "maize", {"0338"})
    assert s.months == [10, 11, 12, 1, 2, 3, 4]          # each edge month is in 1 of 2 AEZs = 0.5


def test_plausibility_gate():
    from pipeline.transforms.seasons import Season, plausible

    clim = {m: (100.0 if m in (6, 7, 8, 9) else 5.0) for m in range(1, 13)}
    wet = Season("sorghum", 6, 10, [6, 7, 8, 9, 10], False, 3, 3)
    dry = Season("sorghum", 1, 5, [1, 2, 3, 4, 5], False, 1, 1)
    long = Season("sorghum", 6, 3, [6, 7, 8, 9, 10, 11, 12, 1, 2, 3], True, 3, 3)
    assert plausible(wet, clim)[0]
    ok, why = plausible(dry, clim)
    assert not ok and "rainfall" in why
    ok, why = plausible(long, clim)
    assert not ok and "months" in why
