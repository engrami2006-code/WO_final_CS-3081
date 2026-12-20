"""One-call irrigation pipeline: raw inputs -> percepts -> KB agent -> explained decision.

This is the entry point used by ``demo.py`` and the benchmarks. It reuses the WO AI core
(perception, forward chaining with conflict resolution, backward chaining, explanations) and
adds a small *input sanity layer* (new for this course repo): implausible numbers are treated
as **missing**, never as facts, so the agent asks for them instead of reasoning from them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from typing import Any

from wo.agronomy.fao56 import CropParams
from wo.ai.agent import IRRIGATION_CATEGORIES, KBAgent
from wo.ai.knowledge_base import reference_data as ref
from wo.ai.knowledge_base.loader import KnowledgeSnapshot, load_reference_knowledge
from wo.ai.perception.irrigation import IrrigationContext, WeatherDay, perceive_irrigation

# Plausible physical ranges (daily). Values outside are rejected as sensor / typing errors.
ET0_RANGE_MM = (0.0, 15.0)        # FAO-56: daily ET0 rarely exceeds 12 mm even in deserts
RAIN_RANGE_MM = (0.0, 300.0)      # > 300 mm/day is beyond any recorded daily total in the region

ACTION_LABEL = {
    "action_full_irrigation": "FULL",
    "action_deficit_irrigation": "DEFICIT",
    "action_critical_supply": "CRITICAL",
    "action_postpone_irrigation": "POSTPONE",
    "action_no_irrigation": "NONE",
}
INSUFFICIENT = "INSUFFICIENT_DATA"


@lru_cache(maxsize=1)
def knowledge() -> KnowledgeSnapshot:
    return load_reference_knowledge()


@lru_cache(maxsize=1)
def crop_table() -> dict[str, dict[str, Any]]:
    return {r["code"]: r for r in ref.crop_rows()}


def crop_params(code: str) -> tuple[CropParams, dict[str, Any]]:
    row = crop_table()[code]
    cp = CropParams(row["name_en"], row["kc_ini"], row["kc_mid"], row["kc_end"], row["l_ini"], row["l_dev"],
                    row["l_mid"], row["l_late"], row["max_height_m"], row["is_perennial"], row["ky"])
    return cp, row


@dataclass
class IrrigationInput:
    crop: str
    area_m2: float
    efficiency: float
    target_date: date
    planting_date: date | None
    available_water_l: float | None
    et0_mm: float | None
    precipitation_mm: float | None
    weather_age_hours: float | None = 1.0   # None + no data -> weather unavailable
    label: str = ""


@dataclass
class IrrigationOutcome:
    label: str                      # FULL | DEFICIT | CRITICAL | POSTPONE | NONE | INSUFFICIENT_DATA
    amount_l: float | None
    certainty: str
    reason: str
    missing: list[str] = field(default_factory=list)       # what the agent asks the user for
    issues: list[str] = field(default_factory=list)        # inputs rejected by the sanity layer
    fired_rules: list[str] = field(default_factory=list)
    data_quality: str = ""
    explanation: dict[str, Any] = field(default_factory=dict)


def sanitize(inp: IrrigationInput) -> tuple[IrrigationInput, list[str]]:
    """Return a copy where implausible numbers are replaced by None (= unknown) plus the issue list."""
    issues: list[str] = []
    et0, rain, avail = inp.et0_mm, inp.precipitation_mm, inp.available_water_l
    if et0 is not None and not ET0_RANGE_MM[0] <= et0 <= ET0_RANGE_MM[1]:
        issues.append(f"ET0 = {et0} mm/day is outside {ET0_RANGE_MM}; treated as missing")
        et0 = None
    if rain is not None and not RAIN_RANGE_MM[0] <= rain <= RAIN_RANGE_MM[1]:
        issues.append(f"precipitation = {rain} mm is outside {RAIN_RANGE_MM}; treated as missing")
        rain = None
    if avail is not None and avail < 0:
        issues.append(f"available water = {avail} L is negative; treated as missing")
        avail = None
    clean = IrrigationInput(inp.crop, inp.area_m2, inp.efficiency, inp.target_date, inp.planting_date, avail,
                            et0, rain, inp.weather_age_hours, inp.label)
    return clean, issues


def recommend(inp: IrrigationInput) -> IrrigationOutcome:
    kb = knowledge()
    clean, issues = sanitize(inp)
    cp, row = crop_params(clean.crop)
    have_weather = clean.et0_mm is not None or clean.precipitation_mm is not None
    weather = WeatherDay(status="fresh" if have_weather else "unavailable",
                         age_hours=clean.weather_age_hours if have_weather else None,
                         et0_mm=clean.et0_mm, precipitation_mm=clean.precipitation_mm)
    ctx = IrrigationContext(crop=cp, crop_name_en=row["name_en"], crop_name_ar=row["name_ar"],
                            area_m2=clean.area_m2, efficiency=clean.efficiency,
                            efficiency_source="given", target_date=clean.target_date,
                            planting_date=clean.planting_date, stage_override=None,
                            available_water_l=clean.available_water_l,
                            available_source="given" if clean.available_water_l is not None else None,
                            weather=weather, params=kb.params)
    perception = perceive_irrigation(ctx)
    result = perception.calculation["result"]
    amounts = {"action_full_irrigation": result.get("gross_l"),
               "action_deficit_irrigation": clean.available_water_l,
               "action_critical_supply": clean.available_water_l,
               "action_postpone_irrigation": 0.0, "action_no_irrigation": 0.0}
    agent = KBAgent(kb, IRRIGATION_CATEGORIES)
    cycle = agent.run_cycle(perception.percepts, perception.variables, focus_group="irrigation_action",
                            goals=["irrigate_today", "skip_irrigation_today"], amounts=amounts,
                            calculation=perception.calculation, data_quality=perception.data_quality)
    ex = cycle.explanation
    rec = ex["recommendation"]
    if rec is None:
        missing = sorted({h["en"] for m in ex["missing_data"] for h in m["hints"]})
        return IrrigationOutcome(INSUFFICIENT, None, ex["certainty"], ex["reason_en"], missing, issues,
                                 ex["fired_codes"], ex["data_quality"], ex)
    return IrrigationOutcome(ACTION_LABEL[rec["action"]], rec["amount_l"], ex["certainty"], ex["reason_en"],
                             [], issues, ex["fired_codes"], ex["data_quality"], ex)
