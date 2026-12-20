"""Agent vs fixed-rule baseline on the labelled cases. Writes results/irrigation_cases.csv and .json."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from cases import CASES  # noqa: E402

from wo.baselines import fixed_rule_irrigation  # noqa: E402
from wo.pipeline import INSUFFICIENT, recommend  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "results"


def run() -> dict:
    rows = []
    for c in CASES:
        a = recommend(c["input"])
        b = fixed_rule_irrigation(c["input"])
        exp = c["expected"]
        rows.append({
            "id": c["id"], "group": c["group"], "note": c["note"], "expected": exp,
            "agent": a.label, "agent_ok": a.label == exp, "agent_amount_l": a.amount_l,
            "baseline": b.label, "baseline_ok": b.label == exp, "baseline_amount_l": b.amount_l,
            # fabricated = the method gave a concrete action although the right answer is "ask for data"
            "baseline_fabricated": exp == INSUFFICIENT and b.label != INSUFFICIENT,
            "agent_fabricated": exp == INSUFFICIENT and a.label != INSUFFICIENT,
            "agent_missing_data": "; ".join(a.missing), "agent_issues": "; ".join(a.issues),
            "stale_alert": "R-ALR-002" in a.fired_rules,
        })
    def acc(key, group=None):
        sel = [r for r in rows if group is None or r["group"] == group]
        return sum(r[key] for r in sel), len(sel)
    summary = {
        "agent": {g: acc("agent_ok", g) for g in (None, "normal", "difficult")},
        "baseline": {g: acc("baseline_ok", g) for g in (None, "normal", "difficult")},
        "agent_fabricated": sum(r["agent_fabricated"] for r in rows),
        "baseline_fabricated": sum(r["baseline_fabricated"] for r in rows),
        "n_insufficient_expected": sum(r["expected"] == INSUFFICIENT for r in rows),
        "stale_alert_D09": next(r["stale_alert"] for r in rows if r["id"] == "D09"),
    }
    summary = {k: ({str(g): v for g, v in val.items()} if isinstance(val, dict) else val)
               for k, val in summary.items()}
    OUT.mkdir(exist_ok=True)
    with open(OUT / "irrigation_cases.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (OUT / "irrigation_summary.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2,
                                                            default=str))
    return {"summary": summary, "rows": rows}


if __name__ == "__main__":
    r = run()
    for row in r["rows"]:
        flag = "" if row["agent_ok"] else "  <-- AGENT MISMATCH"
        print(f"{row['id']} exp={row['expected']:<18} agent={row['agent']:<18} base={row['baseline']:<9}{flag}")
    print(json.dumps(r["summary"], indent=1))
