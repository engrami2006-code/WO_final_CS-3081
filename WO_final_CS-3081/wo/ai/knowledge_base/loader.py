"""In-memory knowledge base for the standalone course repository.

The full WO platform loads the same rules from PostgreSQL. Here they are built directly from
``reference_data.py`` so the AI core runs with no database, no web server and no network.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from wo.ai.knowledge_base import reference_data as ref
from wo.ai.logic.syntax import Sentence, parse
from wo.ai.rules.rule import HornRule, build_rule


@dataclass
class KnowledgeSnapshot:
    version: int
    rules: list[HornRule]
    params: dict[str, Any]
    axioms: dict[str, Sentence]
    percepts: dict[str, dict[str, Any]]
    param_meta: dict[str, dict[str, Any]] = field(default_factory=dict)
    kb_id: Any = "reference"

    @property
    def percept_symbols(self) -> set[str]:
        return set(self.percepts)

    def rules_in(self, *categories: str) -> list[HornRule]:
        return [r for r in self.rules if r.category in categories]

    def rule(self, code: str) -> HornRule | None:
        return next((r for r in self.rules if r.code == code), None)

    def param(self, key: str) -> Any:
        if key not in self.params:
            raise KeyError(f"Knowledge-base parameter '{key}' is not defined")
        return self.params[key]


def load_reference_knowledge() -> KnowledgeSnapshot:
    """Build the KB (39 Horn rules, axioms, parameters, percept catalog) from reference data."""
    rules = []
    for row in sorted(ref.rule_rows(), key=lambda r: r["code"]):
        meta = {k: row[k] for k in ("name_en", "name_ar", "recommendation_en", "recommendation_ar",
                                    "explanation_en", "explanation_ar", "severity", "source")}
        rules.append(build_rule(row["code"], row["antecedent"], row["consequent"],
                                priority=row["priority"], action_group=row["action_group"],
                                category=row["category"], meta=meta))
    params, meta, axioms = {}, {}, {}
    for f in ref.FACTS:
        params[f["key"]] = f["value"]
        meta[f["key"]] = {"kind": f["kind"], "unit": f["unit"], "source": f["source"]}
    for a in ref.axioms():
        axioms[a["key"]] = parse(str(a["value"]))
    percepts = {p["symbol"]: {"category": p["category"], "description_en": p["description_en"],
                              "description_ar": p["description_ar"], "depends_on": list(p["depends_on"]),
                              "threshold_key": p["threshold_key"]} for p in ref.percept_rows()}
    return KnowledgeSnapshot(version=1, rules=rules, params=params, axioms=axioms, percepts=percepts,
                             param_meta=meta)
