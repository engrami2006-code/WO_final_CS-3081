"""Irrigation scheduling CSP: AC-3 + MRV + LCV + forward checking vs plain backtracking."""

from __future__ import annotations

import csv
import json
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from wo.baselines import PlainBacktrackingCSP  # noqa: E402
from wo.optimization.scheduling.csp import IrrigationCSP, IrrigationTask, ScheduleSpec, parse_hhmm  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"
MAX_BT = 20000


def spec(**kw) -> ScheduleSpec:
    base = dict(slot_minutes=30, window_start_min=parse_hhmm("05:00"), window_end_min=parse_hhmm("21:00"),
                blocked=[(parse_hhmm("11:00"), parse_hhmm("15:00"))], pump_capacity_lph=6000,
                daily_limit_l=None, max_backtracks=MAX_BT)
    return ScheduleSpec(**(base | kw))


FAMILIES = {"heavy": (30, 90), "light": (15, 45)}   # volume range in hundreds of litres


def instance(rng: random.Random, n: int, family: str = "heavy") -> list[IrrigationTask]:
    # flows 2500-5000 L/h so many pairs cannot share the 6000 L/h pump
    lo, hi = FAMILIES[family]
    return [IrrigationTask(f"t{i:02d}", f"Block {i}", rng.randint(lo, hi) * 100, rng.randint(25, 50) * 100)
            for i in range(n)]


def run(solver_cls, tasks, sp):
    res = solver_cls(sp, tasks).solve()
    s = res.stats
    return {"status": res.status, "assignments": s.assignments, "backtracks": s.backtracks,
            "runtime_ms": round(s.runtime_ms, 2)}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    rng = random.Random(3081)
    rows = []
    for fam in FAMILIES:
        for n in (6, 8, 10, 12, 14):
            for k in range(30):
                tasks = instance(rng, n, fam)
                for name, cls in (("wo_csp", IrrigationCSP), ("plain_bt", PlainBacktrackingCSP)):
                    r = run(cls, tasks, spec())
                    rows.append({"family": fam, "n_tasks": n, "instance": k, "method": name, **r})
    with open(OUT / "csp_instances.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = {}
    for fam, n in [(f, n) for f in FAMILIES for n in (6, 8, 10, 12, 14)]:
        summary[f"{fam}_{n}"] = {}
        for m in ("wo_csp", "plain_bt"):
            sel = [r for r in rows if r["family"] == fam and r["n_tasks"] == n and r["method"] == m]
            summary[f"{fam}_{n}"][m] = {
                "solved": sum(r["status"] == "solved" for r in sel),
                "infeasible": sum(r["status"] == "infeasible" for r in sel),
                "limit": sum(r["status"] == "limit_reached" for r in sel),
                "mean_backtracks": round(statistics.mean(r["backtracks"] for r in sel), 1),
                "mean_assignments": round(statistics.mean(r["assignments"] for r in sel), 1),
                "mean_ms": round(statistics.mean(r["runtime_ms"] for r in sel), 2)}
    # Agreement: when both finish, do they agree on solvable / infeasible?
    disagree = 0
    for fam, n, k in [(f, n, k) for f in FAMILIES for n in (6, 8, 10, 12, 14) for k in range(30)]:
        if True:
            a = next(r for r in rows if r["family"] == fam and r["n_tasks"] == n and r["instance"] == k and r["method"] == "wo_csp")
            b = next(r for r in rows if r["family"] == fam and r["n_tasks"] == n and r["instance"] == k and r["method"] == "plain_bt")
            if "limit_reached" not in (a["status"], b["status"]) and a["status"] != b["status"]:
                disagree += 1
    # Difficult case: the case from the app's demo -- 5 blocks, narrow window, pump too small for pairs
    hard_tasks = [IrrigationTask(f"h{i}", f"H{i}", 6000, 4000) for i in range(6)]
    hard_spec = spec(window_start_min=parse_hhmm("05:00"), window_end_min=parse_hhmm("11:00"), blocked=[],
                     pump_capacity_lph=6000)
    hard = {"wo_csp": run(IrrigationCSP, hard_tasks, hard_spec), "plain_bt": run(PlainBacktrackingCSP, hard_tasks, hard_spec),
            "note": "6 blocks x 1.5 h, none may overlap (4000+4000>6000 L/h) but the window has only 6 h = 4 blocks"}
    unsat = spec(pump_capacity_lph=2500)
    hard["pump_too_small"] = IrrigationCSP(unsat, instance(random.Random(1), 4)).solve().message
    out = {"summary": summary, "disagreements_when_both_finish": disagree, "hard": hard}
    (OUT / "csp_summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
