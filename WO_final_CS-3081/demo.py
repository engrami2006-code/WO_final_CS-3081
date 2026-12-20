"""WO knowledge-based irrigation agent: demo (about 10 seconds, no network, no database).

    python demo.py

Part 1  normal case          full data -> explained decision (forward chaining + conflict resolution)
Part 2  difficult case       missing / wrong data -> the agent asks for data instead of guessing
Part 3  land distribution    A* vs BFS (nodes expanded, production)
Part 4  irrigation schedule  CSP (AC-3, MRV, LCV, forward checking) vs plain backtracking
"""

from __future__ import annotations

from datetime import date

from wo.baselines import PlainBacktrackingCSP, fixed_rule_irrigation
from wo.optimization.land_distribution.problem import CropOption, LandProblem
from wo.optimization.land_distribution.search import astar, bfs, ucs
from wo.optimization.scheduling.csp import IrrigationCSP, IrrigationTask, ScheduleSpec, hhmm, parse_hhmm
from wo.pipeline import IrrigationInput, recommend

LINE = "=" * 78


def show(title: str) -> None:
    print(f"\n{LINE}\n{title}\n{LINE}")


def print_decision(inp: IrrigationInput) -> None:
    out = recommend(inp)
    base = fixed_rule_irrigation(inp)
    print(f"Agent    : {out.label}" + (f"  ({out.amount_l:,.0f} L)" if out.amount_l else ""))
    print(f"Reason   : {out.reason}")
    if out.fired_rules:
        print(f"Rules    : {', '.join(out.fired_rules)}")
    if out.issues:
        print("Rejected : " + "; ".join(out.issues))
    if out.missing:
        print("Asks for : " + "; ".join(out.missing))
    print(f"Baseline : {base.label}" + (f"  ({base.amount_l:,.0f} L)" if base.amount_l else "")
          + "   <- fixed rule, fills gaps with defaults")


def main() -> None:
    farm = dict(crop="tomato", area_m2=1000, efficiency=0.9, target_date=date(2026, 6, 10),
                planting_date=date(2026, 4, 15))

    show("PART 1 - Normal case: tomato, 1000 m2 drip, 4,500 L available, ET0 6 mm, no rain")
    print_decision(IrrigationInput(**farm, available_water_l=4500, et0_mm=6.0, precipitation_mm=0.0))

    show("PART 2 - Difficult cases (missing or wrong information)")
    for title, kw in [
        ("2a  ET0 typed as 85 instead of 8.5", dict(available_water_l=9000, et0_mm=85.0, precipitation_mm=0.0)),
        ("2b  weather offline, no manual ET0", dict(available_water_l=9000, et0_mm=None,
                                                  precipitation_mm=None, weather_age_hours=None)),
        ("2c  water not recorded, season already ended",
         dict(available_water_l=None, et0_mm=6.0, precipitation_mm=0.0, planting_date=date(2026, 1, 1))),
    ]:
        print(f"\n--- {title}")
        args = {**farm, **kw}
        print_decision(IrrigationInput(**args))

    show("PART 3 - Land distribution (40 units of 500 m2, limited water)")
    crops = [CropOption("wheat", "Wheat", 456_500, 150, 2, None), CropOption("tomato", "Tomato", 493_500, 2500, 0, None),
             CropOption("cucumber", "Cucumber", 356_500, 1800, 0, None),
             CropOption("date", "Date palm", 1_387_000, 550, 0, 8),
             CropOption("alfalfa", "Alfalfa", 1_387_000, 1100, 0, None),
             CropOption("onion", "Onion", 567_500, 1600, 0, None)]
    problem = LandProblem(crops, 40, 500, 0.55 * 40 * 859_000)
    print(f"Water available: {problem.water_available_l:,.0f} L")
    for name, fn in (("A*", astar), ("UCS", ucs), ("BFS (baseline)", bfs)):
        r = fn(problem)
        alloc = dict(zip([c.name for c in crops], r.state.allocation, strict=True)) if r.state else None
        print(f"{name:<15} production={problem.production(r.state.allocation):>8,.0f} kg  "
              f"nodes expanded={r.nodes_expanded:>6}  time={r.runtime_ms:7.2f} ms")
        if name == "A*":
            print("   allocation (units):", {k: v for k, v in alloc.items() if v})

    show("PART 4 - Irrigation schedule (pump 6000 L/h, window 05:00-21:00, blocked 11:00-15:00)")
    tasks = [IrrigationTask("a", "Tomato", 9000, 3000), IrrigationTask("b", "Cucumber", 6000, 4000),
             IrrigationTask("c", "Lettuce", 4000, 2000), IrrigationTask("d", "Pepper", 7000, 3500)]
    spec = ScheduleSpec(30, parse_hhmm("05:00"), parse_hhmm("21:00"), [(parse_hhmm("11:00"), parse_hhmm("15:00"))],
                        6000)
    for name, cls in (("WO CSP", IrrigationCSP), ("Plain backtracking", PlainBacktrackingCSP)):
        res = cls(spec, tasks).solve()
        s = res.stats
        print(f"{name:<19} status={res.status}  assignments={s.assignments}  backtracks={s.backtracks}")
        if name == "WO CSP":
            for t in tasks:
                st = res.assignments[t.key]
                print(f"   {t.name:<9} {hhmm(st * 30)} - {hhmm((st + res.durations[t.key]) * 30)}")


if __name__ == "__main__":
    main()
