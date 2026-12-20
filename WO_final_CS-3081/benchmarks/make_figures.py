"""Builds figures/architecture.{pdf,png} (Graphviz) and figures/results.{pdf,png} (matplotlib) from results/*.json."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "figures"
FIG.mkdir(exist_ok=True)

C_AGENT, C_BASE, C_ALT1, C_ALT2 = "#0B6E4F", "#9A9A9A", "#2D6CDF", "#D9822B"

DOT = r'''
digraph G {
  rankdir=TB; newrank=true; nodesep=0.35; ranksep=0.35; fontname="Helvetica"; bgcolor="white";
  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, margin="0.12,0.07", color="#555555"];
  edge [fontname="Helvetica", fontsize=9, color="#555555", arrowsize=0.7];

  subgraph cluster_env { label="Environment (one farm, one day)"; fontsize=11; style="dashed"; color="#999999";
    farm [label="Farm records\ncrop, area, planting date,\nefficiency, water available", fillcolor="#EAF2FB"];
    wx   [label="Weather\nET0, rain (may be\nmissing / stale / wrong)", fillcolor="#EAF2FB"];
  }
  san  [label="Sanity layer\nimplausible value\n= missing", fillcolor="#FFF3DC"];
  per  [label="Perception\nnumbers -> percepts\n(true / false / UNKNOWN)", fillcolor="#FFF3DC"];

  subgraph cluster_agent { label="Knowledge-based agent (TELL / ASK)"; fontsize=11; color="#0B6E4F"; style="rounded";
    kb  [label="Knowledge base\n39 Horn rules, 8 axioms,\n16 FAO-56 parameters", fillcolor="#E3F3EC"];
    fc  [label="Forward chaining\n+ conflict resolution\n(priority, specificity)", fillcolor="#E3F3EC"];
    bc  [label="Backward chaining\n(goal: irrigate today?)\nunknown leaves = missing data", fillcolor="#E3F3EC"];
  }
  exp  [label="Explanation engine\nfacts, rules, why not\nthe alternatives", fillcolor="#FFF3DC"];
  act  [label="Action\nFULL | DEFICIT | CRITICAL\nPOSTPONE | NONE\nor ASK FOR DATA", fillcolor="#D6EBDD", penwidth=2];
  land [label="Land distribution\nA* (admissible h from\nrelaxed fractional problem)", fillcolor="#EEE6FA"];
  csp  [label="Irrigation schedule\nCSP: AC-3, MRV, LCV,\nforward checking", fillcolor="#EEE6FA"];

  {rank=same; farm; wx; land} {rank=same; san; per} {rank=same; fc; bc} {rank=same; exp; act; csp}
  farm -> san; wx -> san; san -> per [label="clean inputs"]; per -> kb [label="TELL"];
  kb -> fc; kb -> bc; fc -> exp [label="ASK (events)"]; bc -> exp [label="ASK (questions)"];
  exp -> act; act -> csp [label="litres per block"]; farm -> land [style=dashed];
}
'''


def architecture() -> None:
    (FIG / "architecture.dot").write_text(DOT)
    for fmt, extra in (("pdf", []), ("png", ["-Gdpi=220"])):
        subprocess.run(["dot", f"-T{fmt}", *extra, str(FIG / "architecture.dot"), "-o", str(FIG / f"architecture.{fmt}")],
                       check=True)


def results() -> None:
    irr = json.loads((RES / "irrigation_summary.json").read_text())["summary"]
    land = json.loads((RES / "land_summary.json").read_text())
    csp = json.loads((RES / "csp_summary.json").read_text())
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                         "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(1, 3, figsize=(10.2, 3.0))

    # (a) irrigation accuracy
    groups = ["normal", "difficult"]
    a = [100 * irr["agent"][g][0] / irr["agent"][g][1] for g in groups]
    b = [100 * irr["baseline"][g][0] / irr["baseline"][g][1] for g in groups]
    x = range(2)
    ax[0].bar([i - 0.19 for i in x], a, 0.38, color=C_AGENT, label="WO agent")
    ax[0].bar([i + 0.19 for i in x], b, 0.38, color=C_BASE, label="Fixed rule")
    for i, (u, v) in enumerate(zip(a, b, strict=True)):
        ax[0].text(i - 0.19, u + 2, f"{u:.0f}%", ha="center")
        ax[0].text(i + 0.19, v + 2, f"{v:.0f}%", ha="center")
    ax[0].set_xticks(list(x), [f"Normal\n(n={irr['agent']['normal'][1]})", f"Difficult\n(n={irr['agent']['difficult'][1]})"])
    ax[0].set_ylim(0, 125); ax[0].set_ylabel("Correct decisions (%)"); ax[0].set_title("(a) Irrigation decision")
    ax[0].legend(frameon=False, loc="upper center", ncol=2, fontsize=8, bbox_to_anchor=(0.5, 1.0))

    # (b) land search nodes
    sizes = sorted(int(k) for k in land["by_size"])
    for alg, col, lab in (("astar", C_AGENT, "A*"), ("ucs", C_ALT1, "UCS"), ("greedy", C_ALT2, "Greedy"), ("bfs", C_BASE, "BFS")):
        ax[1].plot(sizes, [land["by_size"][str(s)][alg]["mean_nodes"] for s in sizes], marker="o", color=col, label=lab)
    ax[1].set_yscale("log"); ax[1].set_xlabel("Land units"); ax[1].set_ylabel("Mean nodes expanded")
    ax[1].set_title("(b) Land distribution search"); ax[1].legend(frameon=False, fontsize=8)

    # (c) CSP: instances decided (solved + proven infeasible) out of 30, heavy family
    ns = [6, 8, 10, 12, 14]
    for m, col, lab in (("wo_csp", C_AGENT, "AC-3+MRV+LCV+FC"), ("plain_bt", C_BASE, "Plain backtracking")):
        y = [csp["summary"][f"heavy_{n}"][m]["solved"] + csp["summary"][f"heavy_{n}"][m]["infeasible"] for n in ns]
        ax[2].plot(ns, [100 * v / 30 for v in y], marker="o", color=col, label=lab)
    ax[2].set_ylim(0, 105); ax[2].set_xlabel("Irrigation blocks"); ax[2].set_ylabel("Decided within budget (%)")
    ax[2].set_title("(c) Irrigation scheduling CSP"); ax[2].legend(frameon=False, fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(FIG / "results.pdf"); fig.savefig(FIG / "results.png", dpi=220)


if __name__ == "__main__":
    architecture()
    results()
    print("figures written to", FIG)
