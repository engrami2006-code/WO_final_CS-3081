# WO: An Irrigation Agent That Asks When Data Is Missing

**CS 3081 Artificial Intelligence · Final Project · Fall 2026 · Section 2**
Effat College of Engineering · Supervisor: Dr Naila Marir

WO (Water Optimization) is a farm irrigation platform. This project rebuilds its **AI core** as a standalone, testable
program and evaluates it against simpler baselines. The core is a **knowledge-based agent** that turns farm and weather
numbers into *true / false / unknown* percepts, reasons over **39 Horn rules** built on the FAO-56 water balance, and
**asks for the missing data** instead of guessing. Two classical modules sit behind it: **A\*** for land distribution
and a **CSP solver** for irrigation scheduling. No machine learning is used.

## Links

| | |
|---|---|
| Video (5 minutes) | [Watch on OneDrive](https://1drv.ms/v/c/1ec253291750da98/IQBZoXSxS_1mT6DnjXvjsDUMAdSMPwhIhQqzqHEGgdYw1DM?e=uB2wSQ) · local copy: [`video/WO_Presentation.mp4`](video/WO_Presentation.mp4) |
| Report (ACL format) | [`submission/1_Report.pdf`](submission/1_Report.pdf) |
| Slides | [`submission/2_Slides.pdf`](submission/2_Slides.pdf) · [`.pptx`](submission/2_Slides.pptx) |
| Poster (A1) | [`submission/3_Poster.pdf`](submission/3_Poster.pdf) |
| Full web platform | [`platform/`](platform/) (React + FastAPI + PostgreSQL) |

## Team

| Member | Student ID | Role |
|---|---|---|
| Rami Alazar | S24109422 | AI coding: agent, rules, chaining, A\* planner, CSP scheduler |
| Juri Alamri | S21107373 | Frontend: React application |
| Albaraa Sait | S23108537 | Backend: FastAPI routes, services, authentication, tests |
| Ghaida Alsaadi | S21107336 | Database, knowledge base, integration of the AI core |

## Results (all numbers come from `python run_benchmarks.py`)

| Measure | Fixed-rule baseline | Our agent |
|---|---|---|
| Correct irrigation decisions (26 labelled cases: 14 normal, 12 difficult) | 11 / 26 (42%) | **26 / 26 (100%)** |
| Invented answers when data was needed (9 cases) | 9 | **0** |
| Land distribution, mean nodes expanded (50 instances) | 17,867 (BFS) · 10,126 (UCS) | **6.7 (A\*)**, optimal in 50 / 50 |
| Irrigation schedules decided, 8 blocks (30 instances) | 15 (plain backtracking) | **27** (AC-3 + MRV + LCV + forward checking) |

**Weakness we report:** a plausible wrong value passes the sanity check. ET0 typed as 14 mm instead of 5 mm gives
+180% water. Changing ET0 and rain by 20% flips the decision in 10.8% of scenarios.
The expected labels were written by the team from FAO-56 reasoning, so this is a test against the specification,
not a field validation. Crop yields in the land experiment are illustrative.

![Results](figures/results.png)

## Quick start

```bash
git clone https://github.com/engrami2006-code/WO_final_CS-3081.git
cd WO_final_CS-3081
pip install -r requirements.txt     # matplotlib and pytest only

python demo.py                      # normal case, difficult cases, A* vs BFS, schedule (about 10 seconds)
python run_benchmarks.py            # regenerates every number in results/ and figures/
python -m pytest -q                 # 53 tests
```

`demo.py` shows, for example, ET0 typed as 85 mm/day: the agent rejects it as impossible and asks for a valid ET0,
while the fixed-rule baseline silently irrigates 9,000 L.

## How the agent works

![Architecture](figures/architecture.png)

1. **Sanity layer** (`wo/pipeline.py`): implausible values (ET0 outside 0 to 15, rain outside 0 to 300, negative water) become *missing*.
2. **Perception** (`wo/ai/perception`): 27 tri-valued percepts. An unknown percept is never told to the knowledge base.
3. **Knowledge base** (`wo/ai/knowledge_base`): 39 Horn rules, 8 axioms, 16 FAO-56 parameters. A DPLL-based validator checks it.
4. **Forward chaining** with conflict resolution (priority, then specificity, then rule code) picks one action:
   FULL, DEFICIT, CRITICAL, POSTPONE, NONE.
5. **Backward chaining** of `irrigate_today` / `skip_irrigation_today`: unknown leaves become the questions the agent asks (`INSUFFICIENT_DATA`).
6. **Explanation**: every answer lists the rules and FAO-56 numbers used.
7. **A\*** (`wo/optimization`) distributes land and water among crops with an admissible heuristic (fractional relaxation).
8. **CSP** (`wo/optimization`) schedules irrigation blocks on one pump with AC-3, MRV, LCV and forward checking.

## Repository layout

```
wo/                 AI core (agent, rules, A*, CSP, FAO-56, pipeline, baselines)
benchmarks/         26 labelled cases, land / CSP / robustness experiments, figure script
tests/              53 tests (including a check that no ML library is used)
results/, figures/  outputs written by run_benchmarks.py
demo.py             working demo
submission/         report, slides, poster
video/              presentation video
platform/           the full WO web platform (this project reuses only its AI core)
docs/               provenance notes and platform screenshots
tools/              make_qr.py (QR codes for the poster)
```

What is reused from the platform and what is new for this course is listed in [`docs/PROVENANCE.md`](docs/PROVENANCE.md).

## The full platform

The AI core is part of a complete web application: farms, crops, water records, weather, hydroponics, an Arabic and
English interface, and pages that show every recommendation with its rule trace and proof tree. See
[`platform/README.md`](platform/README.md) for how to run it with Docker.

| Smart irrigation: rule trace, conflict resolution, backward-chaining proof | Dashboard |
|---|---|
| ![Irrigation trace](docs/screenshots/irrigation-trace-en.png) | ![Dashboard](docs/screenshots/dashboard-en.png) |

| Recommendation detail | Knowledge base logic lab |
|---|---|
| ![Recommendation](docs/screenshots/recommendation-detail-en.png) | ![Logic lab](docs/screenshots/kb-logic-lab-en.png) |

| Land distribution (A\*) | Irrigation schedule (CSP) |
|---|---|
| ![Land](docs/screenshots/land-en.png) | ![Schedule](docs/screenshots/schedule-solved-en.png) |

| Rule validation | Weather |
|---|---|
| ![Validation](docs/screenshots/kb-rule-validation-en.png) | ![Weather](docs/screenshots/weather-en.png) |

| Farms | Hydroponics |
|---|---|
| ![Farms](docs/screenshots/farms-en.png) | ![Hydroponics](docs/screenshots/hydroponics-en.png) |

| Assistant with reasoning | Mobile (Arabic) |
|---|---|
| ![Chatbot](docs/screenshots/chatbot-reasoning-en.png) | ![Mobile](docs/screenshots/mobile-dashboard-ar.png) |

More screenshots (English and Arabic) are in [`platform/docs/screenshots`](platform/docs/screenshots).

## Use of AI tools

AI tools were used to help build the standalone repository, the benchmarks and the first drafts of the report, slides
and poster. The team reviewed, ran and edited the code and documents. See the AI-use statement in the report.

## References

Allen et al. (1998) FAO Irrigation and Drainage Paper 56 · Ara et al. (2021) · Adeyemi et al. (2017) ·
Hart, Nilsson and Raphael (1968) · Mackworth (1977) · Russell and Norvig, *Artificial Intelligence: A Modern Approach*.
Full list in the report.
