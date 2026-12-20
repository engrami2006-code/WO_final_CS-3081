"""Simpler methods used as baselines in the report (see Section 4 and 5).

1. ``fixed_rule_irrigation``  one fixed formula, no knowledge base, no stage logic, no missing-data handling
2. ``PlainBacktrackingCSP``   backtracking with a fixed variable order: no AC-3, MRV, LCV or forward checking
Land distribution uses plain BFS from ``wo.optimization.land_distribution.search`` as its baseline.
"""

from __future__ import annotations

import time

from wo.optimization.scheduling.csp import IrrigationCSP, ScheduleResult
from wo.pipeline import INSUFFICIENT, IrrigationInput, IrrigationOutcome, crop_params

DEFAULT_ET0 = 5.0   # what a naive tool silently assumes when the value is missing (mm/day)


def fixed_rule_irrigation(inp: IrrigationInput) -> IrrigationOutcome:
    """Rule of thumb: gross = Kc_mid * ET0 * area / efficiency, minus raw rain.

    * Kc_mid is used all season (no growth stages, so it never knows the season ended).
    * Rain counts in full (no effective-rain factor).
    * Missing or wrong inputs are replaced by defaults: ET0 = 5 mm, rain = 0, water = enough.
    * Output is FULL / DEFICIT / POSTPONE / NONE (no CRITICAL class, never asks for data).
    """
    cp, _ = crop_params(inp.crop)
    et0 = inp.et0_mm if inp.et0_mm is not None else DEFAULT_ET0
    rain = inp.precipitation_mm if inp.precipitation_mm is not None else 0.0
    etc = cp.kc_mid * et0
    nir = max(0.0, etc - rain)
    gross = nir * inp.area_m2 / inp.efficiency
    avail = inp.available_water_l if inp.available_water_l is not None else gross
    if etc <= 0:
        return IrrigationOutcome("NONE", 0.0, "fixed_rule", "ETc is zero")
    if nir <= 0:
        return IrrigationOutcome("POSTPONE", 0.0, "fixed_rule", "rain >= ETc")
    if avail >= gross:
        return IrrigationOutcome("FULL", gross, "fixed_rule", "gross requirement")
    return IrrigationOutcome("DEFICIT", avail, "fixed_rule", "limited water")


class PlainBacktrackingCSP(IrrigationCSP):
    """Same variables, domains and constraints as the WO scheduler, but naive search.

    Variables are assigned in input order, values are tried in increasing start time, constraints are
    checked only when a value is assigned (no AC-3, no MRV, no LCV, no forward checking).
    """

    def solve(self) -> ScheduleResult:
        t0 = time.perf_counter()
        spec = self.spec
        for key in self.tasks:
            self.domains[key] = self.node_consistent_domain(key)
            if not self.domains[key]:
                return self._fail("window", f"{key}: no feasible start", t0)
        order = list(self.tasks)
        assignment: dict[str, int] = {}
        load: dict[int, float] = {}
        hit = {"limit": False}

        def bt(i: int) -> bool:
            if i == len(order):
                return True
            if self.stats.backtracks >= spec.max_backtracks:
                hit["limit"] = True
                return False
            var = order[i]
            for start in self.domains[var]:
                if not self.fits(var, start, load):
                    continue
                self.stats.assignments += 1
                assignment[var] = start
                for k in self.interval(var, start):
                    load[k] = load.get(k, 0.0) + self.tasks[var].flow_lph
                if bt(i + 1):
                    return True
                for k in self.interval(var, start):
                    load[k] -= self.tasks[var].flow_lph
                del assignment[var]
                self.stats.backtracks += 1
                if hit["limit"]:
                    return False
            return False

        ok = bt(0)
        self.stats.runtime_ms = (time.perf_counter() - t0) * 1000
        if ok:
            return ScheduleResult("solved", dict(assignment), dict(self.duration), "solved", self.stats)
        status = "limit_reached" if hit["limit"] else "infeasible"
        return ScheduleResult(status, {}, dict(self.duration), status, self.stats)


__all__ = ["fixed_rule_irrigation", "PlainBacktrackingCSP", "INSUFFICIENT"]
