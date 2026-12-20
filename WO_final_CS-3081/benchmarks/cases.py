"""Hand-labelled irrigation test cases (expected action decided from FAO-56 reasoning, not from the code).

Farm: 1000 m2 drip (eff 0.9) tomato planted 2026-04-15, target 2026-06-10 (day 56 = development stage,
Kc = 0.9575, so ETc = 0.9575 * ET0 and gross = ETc * 1000 / 0.9). Rain is counted at 80 % (effective).
"""

from __future__ import annotations

from datetime import date

from wo.pipeline import INSUFFICIENT, IrrigationInput

D = date(2026, 6, 10)


def case(label, expected, group, note, **kw):
    base = dict(crop="tomato", area_m2=1000, efficiency=0.9, target_date=D, planting_date=date(2026, 4, 15),
                available_water_l=20000, et0_mm=6.0, precipitation_mm=0.0, weather_age_hours=1.0)
    base.update(kw)
    return {"id": label, "expected": expected, "group": group, "note": note, "input": IrrigationInput(label=label, **base)}


CASES = [
    # ---- normal cases (all information present and plausible) ----
    case("N01", "FULL", "normal", "plenty of water, no rain"),
    case("N02", "FULL", "normal", "2 mm rain is not enough (1.6 < 5.7 mm)", precipitation_mm=2.0),
    case("N03", "DEFICIT", "normal", "4500 L vs ~6380 L needed (70 %)", available_water_l=4500),
    case("N04", "CRITICAL", "normal", "2000 L vs ~6380 L needed (31 % < 50 %)", available_water_l=2000),
    case("N05", "POSTPONE", "normal", "12 mm rain -> 9.6 mm effective > ETc", precipitation_mm=12.0),
    case("N06", "NONE", "normal", "season ended (day 160 > 135)", planting_date=date(2026, 1, 1)),
    case("N07", "NONE", "normal", "not yet planted", planting_date=date(2026, 7, 1)),
    case("N08", "NONE", "normal", "ET0 = 0 so ETc = 0", et0_mm=0.0),
    case("N09", "FULL", "normal", "lettuce, mid stage", crop="lettuce", planting_date=date(2026, 4, 20),
         area_m2=500, efficiency=0.75),
    case("N10", "FULL", "normal", "wheat, initial stage", crop="wheat_spring", planting_date=date(2026, 6, 5),
         area_m2=5000, efficiency=0.75, available_water_l=12000, et0_mm=5.0),
    case("N11", "DEFICIT", "normal", "surface irrigation (eff 0.6): need ~9570 L, have 6000", efficiency=0.6,
         available_water_l=6000),
    case("N12", "FULL", "normal", "date palm, no stage table", crop="date_palm", area_m2=2000, et0_mm=8.0,
         planting_date=date(2020, 1, 1)),
    case("N13", "FULL", "normal", "rain 7 mm -> 5.6 mm effective, just below ETc 5.745", precipitation_mm=7.0,
         available_water_l=5000),
    case("N14", "POSTPONE", "normal", "rain 8 mm -> 6.4 mm effective, just above ETc", precipitation_mm=8.0),
    # ---- difficult cases: missing or wrong information ----
    case("D01", INSUFFICIENT, "difficult", "no weather at all (ET0 and rain missing)", et0_mm=None,
         precipitation_mm=None, weather_age_hours=None),
    case("D02", INSUFFICIENT, "difficult", "rain forecast missing: cannot assume it will not rain",
         precipitation_mm=None),
    case("D03", INSUFFICIENT, "difficult", "available water not recorded", available_water_l=None),
    case("D04", INSUFFICIENT, "difficult", "planting date unknown", planting_date=None),
    case("D05", INSUFFICIENT, "difficult", "wrong: ET0 = -4 mm", et0_mm=-4.0),
    case("D06", INSUFFICIENT, "difficult", "wrong: ET0 = 85 (typo for 8.5)", et0_mm=85.0),
    case("D07", INSUFFICIENT, "difficult", "wrong: rain = 900 mm (typo)", precipitation_mm=900.0),
    case("D08", INSUFFICIENT, "difficult", "wrong: available water = -500 L", available_water_l=-500),
    case("D09", "FULL", "difficult", "weather snapshot 30 h old: decide, but raise the stale alert",
         weather_age_hours=30.0),
    case("D10", INSUFFICIENT, "difficult", "everything missing", et0_mm=None, precipitation_mm=None,
         weather_age_hours=None, planting_date=None, available_water_l=None),
    case("D11", "NONE", "difficult", "rain missing but ET0 = 0: no demand, so the answer is still known",
         et0_mm=0.0, precipitation_mm=None),
    case("D12", "NONE", "difficult", "water and weather missing but season ended: answer is still known",
         planting_date=date(2026, 1, 1), available_water_l=None, et0_mm=None, precipitation_mm=None,
         weather_age_hours=None),
]
