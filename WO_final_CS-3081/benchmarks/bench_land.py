"""Land distribution: A* vs UCS vs Greedy vs BFS (baseline). Writes results/land_*.csv/json."""

from __future__ import annotations

import csv
import json
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wo.agronomy.fao56 import seasonal_gross_requirement_l_per_m2  # noqa: E402
from wo.optimization.land_distribution.problem import CropOption, LandProblem  # noqa: E402
from wo.optimization.land_distribution.search import ALGORITHMS  # noqa: E402
from wo.pipeline import crop_params  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
UNIT_M2 = 500.0
ET0_SEASON = 6.0       # mm/day, constant mean ET0 used for planning (assumption)
EFFICIENCY = 0.75      # sprinkler
# Illustrative production per 500 m2 unit in kg (assumption for the benchmark, NOT measured data)
YIELD_KG_PER_UNIT = {"tomato": 2500, "cucumber": 1800, "lettuce": 900, "wheat_spring": 150,
                     "maize_grain": 330, "onion_dry": 1600, "date_palm": 550, "alfalfa": 1100}
CROPS = list(YIELD_KG_PER_UNIT)


def crop_options(codes: list[str], rng: random.Random | None = None) -> list[CropOption]:
    out = []
    for i, code in enumerate(codes):
        cp, row = crop_params(code)
        w = seasonal_gross_requirement_l_per_m2(cp, ET0_SEASON, EFFICIENCY)["gross_l_per_m2"] * UNIT_M2
        mn = 2 if code == "wheat_spring" else 0              # staple minimum (food security rule)
        mx = 8 if code == "date_palm" else None
        v = YIELD_KG_PER_UNIT[code]
        if rng is not None:                                   # +-25 % noise so random instances differ
            v *= rng.uniform(0.75, 1.25)
        out.append(CropOption(code, row["name_en"], round(w, 1), round(v, 1), mn, mx))
    return out


def make_instance(rng: random.Random, units: int, m: int, water_share: float) -> LandProblem:
    codes = rng.sample(CROPS, m)
    if "wheat_spring" not in codes:
        codes[0] = "wheat_spring"
    crops = crop_options(codes, rng)
    full = sum(c.water_per_unit_l for c in crops) / len(crops) * units
    return LandProblem(crops, units, UNIT_M2, water_share * full)


def run_all(p: LandProblem, limit: int = 200_000) -> dict:
    res = {}
    for name, fn in ALGORITHMS.items():
        r = fn(p, node_limit=limit)
        res[name] = r.summary(p)
    return res


def main() -> None:
    OUT.mkdir(exist_ok=True)
    rng = random.Random(2026)
    rows = []
    for units in (10, 20, 30, 40, 60):
        for k in range(10):
            m = rng.choice([4, 5, 6])
            p = make_instance(rng, units, m, rng.choice([0.5, 0.65, 0.8]))
            res = run_all(p)
            opt = res["ucs"]["production"] if res["ucs"]["found"] else res["astar"]["production"]
            for alg, s in res.items():
                rows.append({"units": units, "instance": k, "crops": m, "algorithm": alg,
                             "found": s["found"], "production": s["production"],
                             "gap_pct": None if not s["found"] or not opt else round((opt - s["production"]) / opt * 100, 3),
                             "nodes_expanded": s["nodes_expanded"], "runtime_ms": s["runtime_ms"],
                             "limit_reached": s["limit_reached"]})
    with open(OUT / "land_instances.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    summary = {}
    for alg in ALGORITHMS:
        sel = [r for r in rows if r["algorithm"] == alg]
        ok = [r for r in sel if r["found"]]
        summary[alg] = {
            "instances": len(sel), "solved": len(ok),
            "optimal": sum(1 for r in ok if abs(r["gap_pct"] or 0) < 1e-6),
            "mean_gap_pct": round(statistics.mean(r["gap_pct"] for r in ok), 2) if ok else None,
            "mean_nodes": round(statistics.mean(r["nodes_expanded"] for r in sel), 1),
            "median_nodes": statistics.median(r["nodes_expanded"] for r in sel),
            "mean_runtime_ms": round(statistics.mean(r["runtime_ms"] for r in sel), 2),
            "limit_hits": sum(r["limit_reached"] for r in sel),
        }
    by_size = {}
    for units in (10, 20, 30, 40, 60):
        by_size[units] = {}
        for alg in ALGORITHMS:
            sel = [r for r in rows if r["algorithm"] == alg and r["units"] == units]
            by_size[units][alg] = {"mean_nodes": round(statistics.mean(r["nodes_expanded"] for r in sel), 1),
                                   "mean_ms": round(statistics.mean(r["runtime_ms"] for r in sel), 2)}

    # Difficult case: water so scarce that only the staple minimum fits (and one that cannot fit at all)
    crops = crop_options(["wheat_spring", "tomato", "date_palm", "alfalfa", "cucumber"])
    tight = LandProblem(crops, 30, UNIT_M2, crops[0].water_per_unit_l * 2 + 1500)
    impossible = LandProblem(crops, 30, UNIT_M2, crops[0].water_per_unit_l * 1)   # staple minimum needs 2 units
    hard = {"tight_water": run_all(tight), "impossible": {"reason": impossible.infeasibility_reason(),
            **{a: ALGORITHMS[a](impossible).summary(impossible) for a in ("astar", "bfs")}}}

    # Showcase instance for the report: 6 real crops, 40 units
    show_crops = crop_options(["wheat_spring", "tomato", "cucumber", "date_palm", "alfalfa", "onion_dry"])
    mean_w = sum(c.water_per_unit_l for c in show_crops) / len(show_crops)
    show = LandProblem(show_crops, 40, UNIT_M2, 0.55 * mean_w * 40)   # water for 55 % of the land at mean demand
    show_res = run_all(show)
    out = {"summary": summary, "by_size": by_size, "hard": hard,
           "showcase": {"water_l": show.water_available_l, "results": show_res,
                        "crops": [(c.name, c.water_per_unit_l, c.value_per_unit, c.min_units, c.max_units) for c in show.crops]}}
    (OUT / "land_summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summary, indent=1))
    print(json.dumps(out["showcase"], indent=1)[:3500])


if __name__ == "__main__":
    main()
