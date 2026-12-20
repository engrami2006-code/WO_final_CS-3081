"""Where does the agent fail? Plausible-but-wrong inputs the sanity layer cannot catch.

Experiment A: 500 random complete scenarios; multiply ET0 and rain by random factors in [0.8, 1.2]
              (+-20 % sensor error). Count how often the decision label changes.
Experiment B: true ET0 = 5 mm/day; the user types a plausible wrong value. Amount error of the answer.
"""

from __future__ import annotations

import json
import random
import sys
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wo.pipeline import IrrigationInput, recommend  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"


def random_scenario(rng: random.Random) -> IrrigationInput:
    crop = rng.choice(["tomato", "cucumber", "lettuce", "onion_dry", "maize_grain", "wheat_spring"])
    target = date(2026, 6, 10)
    planting = target - timedelta(days=rng.randint(5, 70))      # always in season for these crops
    et0 = round(rng.uniform(3.0, 10.0), 2)
    rain = rng.choice([0.0, 0.0, 0.0, round(rng.uniform(0.5, 14.0), 1)])
    area = rng.choice([500, 1000, 2000, 5000])
    eff = rng.choice([0.6, 0.75, 0.9])
    need = 0.9 * et0 * area / eff                                   # rough scale for the water budget
    avail = round(need * rng.uniform(0.2, 1.6), 0)
    return IrrigationInput(crop, area, eff, target, planting, avail, et0, rain, 2.0, "random")


def main() -> None:
    rng = random.Random(81)
    n, flips, by_label = 500, 0, {}
    for _ in range(n):
        s = random_scenario(rng)
        base = recommend(s)
        noisy = replace(s, et0_mm=round(s.et0_mm * rng.uniform(0.8, 1.2), 3),
                        precipitation_mm=round(s.precipitation_mm * rng.uniform(0.8, 1.2), 3))
        nl = recommend(noisy)
        d = by_label.setdefault(base.label, {"n": 0, "flipped": 0})
        d["n"] += 1
        if nl.label != base.label:
            flips += 1
            d["flipped"] += 1
    A = {"scenarios": n, "label_changed": flips, "pct": round(100 * flips / n, 1), "by_label": by_label}

    day = date(2026, 6, 10)
    base = dict(crop="tomato", area_m2=1000, efficiency=0.9, target_date=day,
                planting_date=date(2026, 4, 15), available_water_l=30000, precipitation_mm=0.0)
    truth = recommend(IrrigationInput(et0_mm=5.0, label="truth", **base))
    B = []
    for typed in (3.0, 4.0, 5.0, 7.0, 10.0, 14.0):
        r = recommend(IrrigationInput(et0_mm=typed, label="typed", **base))
        B.append({"typed_et0": typed, "label": r.label, "amount_l": round(r.amount_l, 0),
                  "error_pct": round(100 * (r.amount_l - truth.amount_l) / truth.amount_l, 1)})
    out = {"A_noise": A, "B_wrong_but_plausible": {"true_amount_l": round(truth.amount_l, 0), "rows": B}}
    (OUT / "robustness.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
