"""Main crop season per country and crop, derived from FAO Crop Calendar AEZ records.

Rule (config/sources/crop_calendar.yml, docs/METHODOLOGY.md §11):
  * for each AEZ, the crop's window covers every month from the earliest sowing month to the latest harvest
    month of each session (windows may cross the year end); "all year" sessions are ignored;
  * a month is in season when at least `min_aez_share` of the AEZs listing the crop have it in a window;
  * among contiguous runs of in-season months (circular), the run with the largest summed AEZ count is the
    main season; other runs are reported as secondary seasons and not used;
  * the season total for year Y uses the run's months ending in Y (harvest-year assignment).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Season:
    crop: str
    start_month: int
    end_month: int
    months: list[int]
    crosses_year: bool
    aez_count: int
    records: int
    secondary_runs: list[list[int]] = field(default_factory=list)

    @property
    def length(self) -> int:
        return len(self.months)

    def label(self) -> str:
        names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
        return f"{names[self.start_month - 1]}–{names[self.end_month - 1]}"

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "length": self.length, "label": self.label()}


def window(start: int, end: int) -> list[int]:
    """Months from start to end inclusive, wrapping over December."""
    if not (1 <= start <= 12 and 1 <= end <= 12):
        raise ValueError("month out of range")
    out, m = [start], start
    while m != end:
        m = m % 12 + 1
        out.append(m)
    return out


def _month(d: Any) -> int | None:
    try:
        m = int(str((d or {}).get("month", "")).strip())
    except ValueError:
        return None
    return m if 1 <= m <= 12 else None


def derive_season(records: list[dict[str, Any]], crop: str, crop_ids: set[str], *,
                  min_aez_share: float = 0.5) -> tuple[Season | None, str]:
    per_aez: dict[str, set[int]] = {}
    n_records = 0
    for r in records:
        if str((r.get("crop") or {}).get("id")) not in crop_ids:
            continue
        n_records += 1
        aez = str((r.get("aez") or {}).get("id", "?"))
        for s in r.get("sessions") or []:
            if str(s.get("all_year", "")).lower() == "yes":
                continue
            start = _month(s.get("early_sowing"))
            end = _month(s.get("late_harvest"))
            if start is None or end is None:
                continue
            per_aez.setdefault(aez, set()).update(window(start, end))
    if not per_aez:
        return None, "no dated sessions for this crop"
    n_aez = len(per_aez)
    count = {m: sum(1 for ms in per_aez.values() if m in ms) for m in range(1, 13)}
    inseason = [count[m] >= min_aez_share * n_aez for m in range(1, 13)]
    if all(inseason):
        return None, "crop in season all year at the majority threshold"
    if not any(inseason):
        return None, "no month reaches the majority threshold"
    # circular contiguous runs, starting after an off-season month
    first_off = inseason.index(False)
    runs: list[list[int]] = []
    current: list[int] = []
    for k in range(12):
        m = (first_off + k) % 12 + 1
        if inseason[m - 1]:
            current.append(m)
        elif current:
            runs.append(current)
            current = []
    if current:
        runs.append(current)
    runs.sort(key=lambda r: (sum(count[m] for m in r), len(r)), reverse=True)
    main = runs[0]
    season = Season(crop, main[0], main[-1], main, main[-1] < main[0], n_aez, n_records, runs[1:])
    return season, "ok"


def season_total(monthly: dict[tuple[int, int], float | None], season: Season, year: int) -> float | None:
    """Sum of monthly values for the season ending in `year`; None if any month is missing."""
    vals = []
    for m in season.months:
        y = year - 1 if (season.crosses_year and m >= season.start_month) else year
        v = monthly.get((y, m))
        if v is None:
            return None
        vals.append(v)
    return float(sum(vals))


MAX_SEASON_MONTHS = 8
MIN_RAIN_SHARE = 0.5


def plausible(season: Season, monthly_climatology: dict[int, float], *, max_months: int = MAX_SEASON_MONTHS,
              min_rain_share: float = MIN_RAIN_SHARE) -> tuple[bool, str]:
    """Rainfall analysis needs a rainfed main season: at most `max_months` long and containing at least
    `min_rain_share` of the mean annual rainfall (baseline climatology). Rejects dry-season, flood-recession,
    irrigated and merged multi-season windows without interpreting free-text comments."""
    if season.length > max_months:
        return False, f"season {season.label()} is {season.length} months (> {max_months}): ambiguous or merged seasons"
    annual = sum(monthly_climatology.values())
    if annual <= 0:
        return False, "no rainfall climatology"
    share = sum(monthly_climatology[m] for m in season.months) / annual
    if share < min_rain_share:
        return False, (f"season {season.label()} holds {100 * share:.0f} % of mean annual rainfall (< "
                       f"{100 * min_rain_share:.0f} %): not a rainfed season")
    return True, f"season {season.label()} holds {100 * share:.0f} % of mean annual rainfall"
