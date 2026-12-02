"""Explicit, tested unit conversion dictionary. Native value and unit are always retained."""

from __future__ import annotations

# (raw_unit, display_unit) -> multiplicative factor
CONVERSIONS: dict[tuple[str, str], float] = {
    ("t", "t"): 1.0,
    ("ha", "ha"): 1.0,
    ("kg/ha", "t/ha"): 0.001,
    ("t/ha", "t/ha"): 1.0,
    ("1000 ha", "ha"): 1000.0,
    ("%", "%"): 1.0,
    ("°C", "°C"): 1.0,
    ("kt", "kt CO2eq"): 1.0,   # CO2eq element; GWP basis carried separately (AR5)
    ("kt", "Mt CO2eq"): 0.001,
    ("USD/m3", "USD/m³"): 1.0,
}


class UnitError(ValueError):
    pass


def factor(raw_unit: str, display_unit: str) -> float:
    try:
        return CONVERSIONS[(raw_unit, display_unit)]
    except KeyError as exc:
        raise UnitError(f"no verified conversion from {raw_unit!r} to {display_unit!r}") from exc


def convert(value: float | None, raw_unit: str, display_unit: str) -> float | None:
    if value is None:
        return None
    return value * factor(raw_unit, display_unit)
