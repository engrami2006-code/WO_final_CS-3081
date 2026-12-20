"""Pipeline + baselines: the labelled cases must all be decided correctly by the agent."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))

from cases import CASES  # noqa: E402

from wo.baselines import PlainBacktrackingCSP  # noqa: E402
from wo.optimization.scheduling.csp import IrrigationCSP, IrrigationTask, ScheduleSpec, parse_hhmm  # noqa: E402
from wo.pipeline import INSUFFICIENT, IrrigationInput, recommend, sanitize  # noqa: E402


def test_agent_matches_every_labelled_case():
    wrong = [c["id"] for c in CASES if recommend(c["input"]).label != c["expected"]]
    assert wrong == []


def test_sanity_layer_turns_implausible_numbers_into_missing_data():
    case = next(c for c in CASES if c["id"] == "D06")
    clean, issues = sanitize(case["input"])
    assert clean.et0_mm is None and issues
    out = recommend(case["input"])
    assert out.label == INSUFFICIENT and out.missing


def test_agent_never_invents_a_recommendation_when_data_is_missing():
    for c in CASES:
        if c["expected"] == INSUFFICIENT:
            assert recommend(c["input"]).amount_l is None


def test_plain_backtracking_agrees_with_wo_csp_on_feasibility():
    spec = ScheduleSpec(30, parse_hhmm("05:00"), parse_hhmm("21:00"), [(parse_hhmm("11:00"), parse_hhmm("15:00"))], 6000)
    tasks = [IrrigationTask("a", "A", 9000, 3000), IrrigationTask("b", "B", 6000, 4000),
             IrrigationTask("c", "C", 4000, 2000), IrrigationTask("d", "D", 7000, 3500)]
    assert IrrigationCSP(spec, tasks).solve().status == PlainBacktrackingCSP(spec, tasks).solve().status == "solved"
