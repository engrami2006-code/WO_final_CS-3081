# WO — Water Optimization · Master Build Prompt v2

> Smart Water Management for Agriculture — a Knowledge-Based Intelligent Decision Support System (KB-DSS).
> Course project for an Introduction to Artificial Intelligence course (reference text: Russell & Norvig, *Artificial Intelligence: A Modern Approach*).
>
> v2 keeps every module, rule and constraint from v1. What changed is the engineering: it adds a traceability matrix, precise AI and search specifications, testable acceptance criteria, explicit priorities, and separate deliverables. See `PROMPT_REVIEW_AR.md` for the full change log.

---

## 0. How to use this prompt

- You are a single senior engineer and you deliver working software, not plans. Every requirement below has an **acceptance criterion (AC)**. A requirement is done only when its AC passes.
- Priorities use MoSCoW: **[M]** Must, **[S]** Should, **[C]** Could. If time runs out, finish every [M] before any [S].
- Where this prompt gives a number, use it. Where it says *configurable*, store the value in the Knowledge Base with a `source` and do not hard-code it.
- Report only what you actually ran and verified.

---

## 1. Non-negotiable rules (each stated once)

| # | Rule | Enforcement |
|---|------|-------------|
| R1 | **No fabricated operational data.** Farms, plantings, water records, hydroponic records, weather values, analytics, alerts and recommendations come only from user input, computation on user input, or a real weather response. | Empty states everywhere; no auto-run demo seeds. |
| R2 | **No ML, no Deep Learning, no trained models** (no scikit-learn, TensorFlow, PyTorch, XGBoost, random forests, or classifiers). | `requirements.txt` review + test that imports fail. |
| R3 | **No Generative AI or LLM APIs** (OpenAI, Claude, Gemini, or any other). The chatbot is a deterministic interface to the KB agent. | No such dependency; NLU is rule/pattern based. |
| R4 | **No computer vision and no image upload.** | — |
| R5 | **No IoT/hardware dependency.** Data comes from software and user entry, plus weather when available. | — |
| R6 | **Hydroponics is a core module**, integrated with water, analytics, dashboard, alerts, recommendations, chatbot and the KB. | AC in §9. |
| R7 | **Weather is not a hard dependency.** Online: fetch → validate → snapshot. Offline: latest valid snapshot. None: report unavailable. Never fabricate. | Tests in §19. |
| R8 | **Security is enforced by the backend** (RBAC + resource isolation). The frontend only reflects it. | IDOR tests. |
| R9 | **No claims without evidence.** Keep four quantities distinct: *calculated requirement*, *actual usage*, *apparent savings* and *measured savings*. Measured savings require a recorded baseline. | §14. |
| R10 | **No invented scientific constants.** Every agronomic coefficient carries a `source` field. Decision thresholds that are policy choices are labelled `policy` and are configurable. | KB schema in §6. |

### 1.1 Data policy: resolving the "empty database" contradiction

A knowledge-based system cannot reason with an empty knowledge base. Data falls into two strictly separated classes:

| Class | Examples | How it gets into the DB | Starts empty? |
|---|---|---|---|
| **Reference knowledge** (part of the AI model) | KB rules, percept catalog, FAO-56 crop coefficients and stage lengths, irrigation-method efficiencies, hydroponic reference ranges, policy thresholds | Alembic data migration; each row has `source` | **No.** This *is* the knowledge base. |
| **Operational data** (the user's world) | users, companies, farms, plantings, water records, hydroponic systems/records, weather snapshots, calculations, recommendations, alerts | Created by users or by the system at runtime | **Yes.** |

An optional `scripts/demo_seed.py` may exist. It must never run automatically, and everything it creates must be flagged `is_demo=true` and labelled "DEMO" in the UI.

---

## 2. Course concept → implementation traceability matrix [M]

The examiner must be able to find every course concept in code, tests and UI. Ship this table as `docs/traceability.md`.

| Course concept (R&N chapter) | Where it lives in WO | Code module | Test | UI |
|---|---|---|---|---|
| Knowledge-based agent, TELL/ASK (ch. 7.1) | `KBAgent.tell(percepts)` / `ask(query)` per decision cycle | `app/ai/agent.py` | `test_agent.py` | AI page → agent cycle diagram |
| Knowledge base: facts + rules | DB tables `knowledge_facts`, `knowledge_rules` (versioned) | `app/ai/knowledge_base/` | `test_kb.py` | Knowledge Base page |
| Propositional logic syntax and semantics (7.4) | Parser + AST (`Symbol`, `Not`, `And`, `Or`, `Implies`, `Iff`) + model evaluation | `app/ai/logic/` | `test_logic.py` | Logic Lab |
| Model checking, TT-ENTAILS (7.4.4) | Truth-table entailment over the relevant symbols | `app/ai/logic/model_checking.py` | `test_logic.py` | Logic Lab "Verify by model checking" |
| Satisfiability, DPLL (7.6) | KB consistency validation when rules change | `app/ai/logic/dpll.py` | `test_kb_validation.py` | KB → Validate |
| CNF conversion (7.5.2) | Used by DPLL | `app/ai/logic/cnf.py` | `test_logic.py` | Logic Lab shows CNF |
| Horn clauses and forward chaining, PL-FC-ENTAILS (7.5.4) | System events → recommendations and alerts | `app/ai/inference/forward.py` | `test_inference.py` | Reasoning trace (agenda order) |
| Backward chaining (7.5.4) | Chatbot goals ("Should I irrigate?") → proof tree + missing data | `app/ai/inference/backward.py` | `test_inference.py` | Chat → "How I reasoned" |
| Conflict resolution | Priority → specificity → rule order, inside an exclusive `action_group` | `app/ai/inference/conflict.py` | `test_inference.py` | "Why not the alternatives" |
| Explainability | Explanation contract (§7.7) | `app/ai/explanations/` | `test_explanations.py` | Recommendation card |
| Problem formulation: state, actions, transition, goal, cost (3.1) | Land distribution | `app/optimization/land_distribution/problem.py` | `test_search.py` | Land Distribution page |
| Uninformed search: BFS, UCS (3.4) | Baselines for comparison | `.../search.py` | `test_search.py` | Algorithm comparison table |
| Informed search: Greedy and A* (3.5) | Main optimiser | `.../search.py` | `test_search.py` | Expanded nodes, optimality badge |
| Admissible heuristic from a relaxed problem (3.6) | Fractional-knapsack relaxation | `.../heuristics.py` | `test_search.py` (admissibility checked against UCS) | Heuristic explanation |
| CSP: variables, domains, constraints (ch. 6) | Irrigation time-slot scheduling | `app/optimization/scheduling/csp.py` | `test_csp.py` | Smart Irrigation → Schedule |
| Backtracking + MRV + LCV + forward checking + AC-3 (6.2–6.3) | CSP solver | same | `test_csp.py` | Solver statistics |

---

## 3. Users and roles [M]

| Role | Scope | Can |
|---|---|---|
| `INDIVIDUAL` | Own farms only (no company) | Full CRUD on own data |
| `COMPANY_OWNER` | All farms in own company | CRUD farms; manage company users and farm assignments |
| `FARM_MANAGER` | Assigned farms in own company | Edit farm, plantings, systems, records; run AI |
| `EMPLOYEE` | Assigned farms | Create and view records; run AI; no deletes, no farm edits |
| `SUPER_ADMIN` | Everything | Edit KB rules/facts/parameters; manage users and companies; read audit log |

**AC:** A user of company A who requests any resource of company B by ID (path, query or body) gets **404** (not 403, so existence is not leaked). This holds for every resource type and is covered by parameterised tests.

---

## 4. Architecture [M]

```
React (Vite, TS, Tailwind, Recharts, AR/EN + RTL)
        │  REST/JSON  (JWT Bearer)
FastAPI ── api/ (thin routers) → services/ (business logic) → repositories/ (SQLAlchemy)
        ├── ai/            KB agent, logic, inference, explanations, chatbot NLU
        ├── optimization/  land_distribution (search), scheduling (CSP)
        ├── agronomy/      FAO-56 calculations, hydroponic water balance
        └── integrations/weather/  WeatherProvider ← OpenMeteoProvider
PostgreSQL 16 (Alembic migrations; reference-knowledge data migration)
```

- Routers contain no business logic. Services are pure and testable. Every AI/search component is a pure function of its inputs and has no DB access, so it can be unit-tested and demoed offline.
- Backend: Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2, PostgreSQL. Tests run on SQLite in-memory by default and on PostgreSQL when `TEST_DATABASE_URL` is set. Models use only portable types (`Uuid`, `JSON`, `Numeric`).

---

## 5. Domain model [M]

`User, Company, Farm, FarmMember, Crop, IrrigationMethod, FarmCrop (planting), WaterRecord, WaterCalculation, WaterBaseline, WeatherSnapshot, HydroponicSystem, HydroponicRecord, HydroponicProfile, KnowledgeBase, KnowledgeFact, KnowledgeRule, KnowledgeRuleHistory, Recommendation, Alert, LandDistributionRequest, LandDistributionResult, ChatSession, ChatMessage, AuditLog`

- UUID primary keys, `created_at`/`updated_at`, FKs with explicit `ondelete`, indexes on `(farm_id, recorded_at)` for records and on `company_id`.
- Check constraints: `area_m2 > 0`, `volume_l >= 0`, `0 < efficiency <= 1`, `0 <= ph <= 14`, `ec >= 0`, `latitude ∈ [-90,90]`, `longitude ∈ [-180,180]`.

---

## 6. Knowledge Base schema [M]

**KnowledgeFact** (background facts and parameters): `key, value(JSON), unit, kind ∈ {scientific, policy, axiom}, category, description_en/ar, source, version, is_active`.
- `scientific` must have a non-empty `source`, for example "FAO-56, Allen et al. 1998, Table 12".
- `policy` covers decision thresholds chosen by the operator, such as the critical supply ratio and stale-weather hours. They are labelled as such in the UI.
- `axiom` covers background constraints in propositional logic, such as `¬(stage_initial ∧ stage_mid)`.

**KnowledgeRule:** `code (R-IRR-001), name_en/ar, category, antecedent (formula string), consequent (literal), action_group (nullable), priority (int), recommendation_en/ar, explanation_en/ar, rationale/source, version, is_active`. Every edit writes a `KnowledgeRuleHistory` row and an `AuditLog` row.

**Rule language (Horn form with explicit negative knowledge):**
```
rule      := antecedent "=>" literal
antecedent:= literal ("&" literal)*
literal   := symbol | "~" symbol
symbol    := [a-z][a-z0-9_]*
```
`~x` holds only when `x` is **known false**. It does not hold when `x` is unknown. This keeps rules in Horn form (forward/backward chaining stay sound and complete) and separates "false" from "missing data". For model checking, `~x` is translated to classical `¬x`.

---

## 7. AI core: the Knowledge-Based Agent [M]

### 7.1 Agent cycle (R&N Fig. 7.1)
```
percepts = Perception.build(context)          # numeric data → propositional facts
KB.tell(percepts)                             # TELL
result = KB.ask(query)                        # ASK via FC (events) or BC (questions)
KB.tell(action_taken)                         # record recommendation (audit trail)
```

### 7.2 Perception layer (grounding numbers into symbols)
A **percept catalog** (in the KB) defines each symbol, its data dependencies and its threshold:

| Symbol | True when | Depends on | Threshold kind |
|---|---|---|---|
| `weather_available` | a valid snapshot exists for the farm | weather | — |
| `weather_stale` | snapshot age > `stale_weather_hours` | weather | policy |
| `stage_initial / stage_development / stage_mid / stage_late / season_ended` | days since planting vs FAO-56 stage lengths | planting_date, crop | scientific |
| `et_demand_positive` | ETc > 0 | ET0, Kc | — |
| `rain_covers_demand` | P_eff ≥ ETc | precipitation forecast | scientific (P_eff) |
| `rain_expected` | forecast precipitation ≥ `rain_event_min_mm` | precipitation forecast | policy |
| `water_supply_known` | the farm's available water for the day is recorded | availability | — |
| `water_sufficient` | available ≥ gross requirement | availability, requirement | — |
| `water_limited` | available < gross requirement | same | — |
| `water_critical` | available < `critical_supply_ratio` × gross | same | policy |
| `drought_sensitive_crop` | FAO-33 Ky > 1 | crop.ky | scientific |
| `ph_below_range / ph_above_range / ec_below_range / ec_above_range` | latest record outside the configured system range | hydro record, system ranges | configured/sourced |
| `closed_loop_discharge` | closed system reports discharge > 0 | hydro record | — |
| `usage_spike` | today's usage > `usage_spike_factor` × trailing median (≥ `min_history_days`) | water records | policy |
| `records_missing` | active planting with no record for `missing_record_days` | water records | policy |

Each percept is stored with `{symbol, value: true|false, evidence: {inputs, threshold, comparison}}`. A percept whose inputs are missing is **unknown**: it is not asserted, and it is reported in `missing_data`.

### 7.3 Forward chaining: PL-FC-ENTAILS with an agenda (R&N Fig. 7.15)
Used for **system events** (record created, weather refreshed, recommendation requested). It records the firing order (agenda trace). Mutually exclusive conclusions share an `action_group`. **Conflict resolution:** highest `priority`, then most specific (most antecedent literals), then lowest rule code.

### 7.4 Backward chaining
Used for **user questions**. The goal symbol is chosen by intent (e.g. `irrigate_today`). AND-OR search over rules with loop detection returns a **proof tree**. Unknown leaf percepts become `missing_data`, which the chatbot turns into follow-up questions.

### 7.5 Model checking and consistency
- `TT-ENTAILS(KB ∧ percepts, α)` over the symbols relevant to α. It verifies FC results in the Logic Lab, and both must agree.
- `DPLL` checks the KB on every rule create/edit: (a) KB ∧ axioms is satisfiable; (b) for every pair of rules in the same `action_group` with equal priority, whether their antecedents can be true together under the axioms. If they can, report a **conflict**. (c) Detect subsumed (redundant) rules.

### 7.6 Certainty
Deterministic. `certainty = "entailed"` when the conclusion is logically entailed from known percepts. Add a `data_quality` flag (`fresh | stale_weather | manual_et0`). No probabilities.

### 7.7 Explanation contract (every recommendation)
```json
{
  "recommendation": {"action": "deficit_irrigation", "title": "...", "amount_l": 3120.5, "timing": "..."},
  "reason": "human sentence (AR/EN)",
  "supporting_facts": [{"symbol":"water_limited","value":true,"evidence":{...}}],
  "triggered_rules": [{"code":"R-IRR-003","antecedent":"...","fired_order":2}],
  "alternatives": [{"action":"full_irrigation","rule":"R-IRR-002","status":"not_fired","blocking":["water_sufficient is false"]}],
  "what_could_change": [{"symbol":"water_limited","condition":"available ≥ 4 120 L"}],
  "missing_data": [{"field":"planting_date","why":"needed for stage_*"}],
  "calculation": {"inputs":{...},"parameters":{...},"method":"FAO-56 single Kc","steps":[...]},
  "certainty": "entailed", "data_quality": "fresh",
  "trace": {"engine":"forward","agenda":[...]}
}
```
**AC:** If any required input is missing, there is no recommendation. The response says "Insufficient data to generate a recommendation" / «لا توجد بيانات كافية لإعطاء توصية موثوقة» and lists `missing_data`.

---

## 8. Agronomy calculations (FAO-56) [M]

1. **Stage** from `planting_date` and FAO-56 Table 11 lengths (`L_ini, L_dev, L_mid, L_late`). A manual stage override is allowed and recorded.
2. **Kc(t)** from FAO-56 Table 12 (`Kc_ini, Kc_mid, Kc_end`): constant in the initial and mid stages, and linearly interpolated in development and late season (FAO-56 Eq. 66).
3. **[S] Climatic adjustment** of Kc_mid/Kc_end (FAO-56 Eq. 62) when RHmin and u2 are available: `Kc += [0.04(u2−2) − 0.004(RHmin−45)](h/3)^0.3`. u2 comes from u10 by FAO-56 Eq. 47. Skip the adjustment when inputs are missing, and record that it was skipped.
4. **ET0** from Open-Meteo `et0_fao_evapotranspiration` (FAO Penman-Monteith), or a user-entered `et0_override_mm` (marked `manual_et0`).
5. `ETc = Kc × ET0` (mm/day). `P_eff = effective_rainfall_fraction × P` (scientific parameter with source; configurable). `NIR = max(0, ETc − P_eff)`.
6. `Net volume (L) = NIR (mm) × Area (m²)`, because 1 mm over 1 m² = 1 L. `Gross volume = Net / efficiency`. Default efficiency per method comes from FAO Irrigation Water Management Training Manual 4: surface 0.60, sprinkler 0.75, drip 0.90. A per-planting override is allowed.
7. Every calculation persists `inputs, parameters (with sources), method, step list, result, weather_snapshot_id, user, farm, timestamp`.

**AC:** Unit tests reproduce a hand-computed example to 0.01 mm. Zero or negative area returns 422.

---

## 9. Hydroponics [M]

- Types: `NFT, DWC, EBB_FLOW, DRIP, WICK, AEROPONICS, RAFT, SUBSTRATE`. Each system has: farm, name, type, growing area, plant count, reservoir capacity, open/closed loop, status, optional crop, `ph_min/ph_max/ec_min/ec_max`, and `threshold_source`.
- **Do not apply soil ET equations to hydroponics.** Water management is a measured balance over a record period:
  `Input = Consumed + Discharged + ΔStorage + Losses_measured + Unaccounted`
  Unaccounted is computed only when all terms are present. Also report the recirculation ratio `Recycled/(Recycled+Discharged)`, water per plant per day, and water per m² per day.
- pH/EC ranges are **configured per system**. Reference profiles exist in the KB with sources. If a system has no configured range, there is no range alert, and the system shows "range not configured" as missing data.
- KB rules cover: pH/EC out of range, closed-loop discharge inconsistency, abnormal consumption, and missing records.

**AC:** A record with pH 7.2 when `ph_max = 6.5` creates an explainable alert that cites the rule and the evidence. With no range configured, it creates no alert.

---

## 10. Weather (Open-Meteo) [M]

`WeatherService → WeatherProvider (Protocol) → OpenMeteoProvider` (`https://api.open-meteo.com/v1/forecast`).
- Daily: `et0_fao_evapotranspiration, precipitation_sum, precipitation_probability_max, temperature_2m_max, temperature_2m_min, wind_speed_10m_max`. Optional extended: `minimum_relative_humidity_2m, mean_wind_speed_10m`. On an HTTP 400 for the extended set, retry with the core set. Current: `temperature_2m, relative_humidity_2m, wind_speed_10m, precipitation, weather_code`. Use `wind_speed_unit=ms`, `timezone=auto`, `forecast_days=3`.
- Validate ranges, units and array lengths. An invalid response is rejected, nothing is saved, and the service falls back.
- Snapshot table stores the raw validated payload, `fetched_at`, the farm, and coordinates. Freshness is checked against `stale_weather_hours` (policy).
- `relative_humidity_2m` is **air humidity**, never soil moisture. The UI labels it accordingly.
- Respond with `{status: fresh|cached|unavailable, snapshot, age_hours, message}`.

---

## 11. Smart irrigation and scheduling [M]/[S]

- `POST /irrigation/recommendation {farm_crop_id, date?, available_water_l?, et0_override_mm?}` runs §8, then perception, then FC, and returns the explanation contract. It persists a `Recommendation`.
- **[S] CSP scheduler** `POST /irrigation/schedule`:
  - Variables: one irrigation task per planting (volume L and line flow L/h, which give the required slot count).
  - Domains: allowed start slots in the day window, minus blocked hours (a policy setting, e.g. midday).
  - Constraints: per-slot total flow ≤ pump capacity, tasks are contiguous, everything fits in the window, and the daily total ≤ the source limit.
  - Solver: backtracking + MRV + LCV + forward checking, with AC-3 preprocessing. Return the schedule and statistics (assignments, backtracks), or `infeasible` with the violated constraint.

---

## 12. Smart land distribution: search [M]

**Primary objective (explicit):** maximise total expected production (kg, or value if prices are given) subject to available water W (L/season), land N units of size u (m²), and per-crop `min_units` (from production targets) and `max_units`.

Formulation (R&N 3.1):
- **State:** `(i, units_used, water_used, allocation[0..i-1])`, with crops decided in a fixed order (this removes permutation symmetry).
- **Actions:** choose `n_i ∈ [min_i, max_i]` for crop i that keeps units ≤ N and water ≤ W.
- **Transition:** append `n_i` and update the totals.
- **Goal test:** `i = m` (all crops decided). Remaining units are fallow.
- **Step cost:** `n_i · (p_max − p_i)`, plus `(N − units_used) · p_max` for fallow at the goal, where p is production per unit. All costs ≥ 0. Minimising the total cost equals `N·p_max − Production`, so it maximises production.
- **Heuristic h:** `remaining_units·p_max − UB`, where UB is the **fractional knapsack relaxation** of the remaining crops under the remaining water and land (respecting the max bounds). UB ≥ any feasible completion, so h ≤ the true remaining cost. h is **admissible**, and A* is optimal for the selected objective.
- **Secondary objective [S]:** minimise water subject to the production targets.
- **Algorithms compared:** BFS (first goal found; not optimal under non-uniform costs), UCS (optimal, h=0), Greedy best-first (h only; not optimal), A* (optimal). Report nodes expanded, max frontier, solution cost, optimality and runtime.
- **Output:** allocation per crop (units, m², water L, production), feasibility, objective value, the binding constraints, search stats, and the statement *"Optimal under the selected objective and constraints."* Never claim universal optimality.

**AC:** A* cost == UCS cost on 50 random instances (property test), and A* expands ≤ UCS nodes. Infeasible minimums return `infeasible` with the violated constraint.

---

## 13. Chatbot: deterministic conversational interface [M]

Pipeline: `normalize → detect intent → extract entities → dialogue state (slot filling) → goal → BC/FC → template response (AR/EN)`.
- **Arabic normalization:** strip tashkeel and tatweel; unify `أإآ→ا`, `ة→ه`, `ى→ي`; convert Arabic-Indic digits.
- **Intents** (weighted keyword/pattern sets, AR + EN): `irrigation_advice, water_requirement, water_usage, hydroponic_status, weather, alerts, explain_last, land_distribution, help, greeting`. A tie or score below the threshold returns a clarification with options.
- **Entities:** resolved against the **user's own** farms, plantings (crop names AR/EN + aliases), hydroponic systems, dates (today/tomorrow/اليوم/بكرة), and quantities with units (L, m³, لتر).
- **Slot filling:** backward chaining's `missing_data` drives the follow-up questions. If there is more than one candidate planting, the bot asks which one (quick-reply chips). Session state is persisted.
- **Answers only from** app data, KB facts/rules, deterministic calculations and available weather. Otherwise: «لا توجد بيانات كافية لإعطاء توصية موثوقة» and the list of missing items.

**AC:** «هل أسقي الطماطم اليوم؟» with one tomato planting and complete data → recommendation + rules + facts. With two tomato plantings → disambiguation. With no available-water entry → asks for it.

---

## 14. Water management, analytics, alerts, impact [M]

- Records: farm, optional planting or hydroponic system, timestamp, volume, source, type, notes.
- Aggregates: day/week/month/year totals, average, min/max, trend (difference between consecutive periods), farm/crop comparison, L/m², L/plant. A metric needs at least `min_history_days` of data to be shown; otherwise the UI shows the empty state.
- Alerts are produced by forward chaining over `alert`-category rules after each relevant event. They are deduplicated by `dedupe_key`, carry evidence, and have status `open/acknowledged/resolved`.
- **Impact:** a `WaterBaseline` is a measured historical period (L, m², days). *Measured savings* = baseline L/m²/day − current L/m²/day (both measured, with enough days). *Apparent savings* = calculated requirement − actual usage, labelled "may reflect under-irrigation or unrecorded use". Without a baseline, measured savings show "Not available — record a baseline".

---

## 15. Security [M]

JWT (HS256, expiry) and Argon2id hashing; RBAC + resource policy service (`require_farm_access(user, farm_id, permission)`); Pydantic validation; SQLAlchemy parameterised queries; CORS from env; security headers; login rate limiting; uniform error envelope `{error:{code,message,details}}` with no stack traces; secrets only in env; an audit log for login, user/company/farm creation, records, recommendations, KB edits and admin actions; structured JSON logs that never contain secrets.

---

## 16. API catalog [M]
Prefix `/api`. Auth: `POST /auth/register|login|logout`, `GET/PATCH /users/me`. Users/companies: `GET/POST /users`, `PATCH /users/{id}`, `GET/POST /companies`, `GET /companies/{id}/farms`. Farms: CRUD `/farms`, `GET/POST /farms/{id}/members`, `GET/POST /farms/{id}/crops`, `GET/PATCH/DELETE /farm-crops/{id}`. Crops: `GET/POST /crops`, `GET /irrigation/methods`. Water: `GET/POST /water/records`, `DELETE /water/records/{id}`, `GET /water/analytics`, `POST/GET /water/calculations`, `POST/GET /water/baselines`, `GET /water/impact`. Hydroponics: CRUD `/hydroponics`, `GET/POST /hydroponics/{id}/records`, `GET /hydroponics/{id}/balance`, `GET /hydroponics/profiles`. Weather: `GET /weather/{farm_id}`, `POST /weather/{farm_id}/refresh`. AI: `POST /irrigation/recommendation`, `POST /irrigation/schedule`, `POST /chatbot/query`, `GET /knowledge-base/{facts|rules|percepts}`, `POST /knowledge-base/validate`, `POST /knowledge-base/ask`, `GET /recommendations`, `GET /alerts`, `POST /alerts/evaluate`. Search: `POST /land-distribution/optimize`, `GET /land-distribution/requests`. Analytics: `GET /dashboard/summary`, `GET /analytics/overview`. Admin: `/admin/users`, `/admin/audit-logs`. Paginated lists use `?page&size`. OpenAPI includes tags, schemas, error models and examples.

---

## 17. Frontend [M]

React + TypeScript + Vite + Tailwind + Recharts + React Router + TanStack Query. **Bilingual Arabic/English with full RTL** (`dir` switches on `<html>`; logical CSS properties; Arabic font IBM Plex Sans Arabic bundled locally so it works offline).

Pages: Login, Register, Dashboard, Farms, Farm Details, Crops library, Water Management, Water Calculations, Hydroponics, Hydroponic System Details, Smart Irrigation (+ Schedule), Analytics (+ Impact), Weather, Alerts, Chatbot, Land Distribution, Knowledge Base (+ Validate + Logic Lab), Recommendations, Profile, Admin.

**Design system.** Premium AgriTech/WaterTech. Palette tokens: forest `#0F3D2E`, emerald `#10B981`, teal `#0D9488`, water `#0EA5E9`, earth accent `#C2410C` (sparingly), neutrals off-white/gray. Rounded cards, soft shadows, clear hierarchy, icon navigation, skeleton loaders, subtle transitions (respecting `prefers-reduced-motion`). Numbers animate only for real values.

**Explainable AI UI:** the flow `KB → Facts → Rules → Inference → Recommendation → Explanation` as nodes. The recommendation card has the sections *Recommendation · Why? · Facts used · Rules triggered · Why not alternatives · What could change this · Missing data*.

**Hydroponics UI:** system-type cards, reservoir gauge, a water-flow diagram (input → consumed / recycled / discharged / losses), and a pH/EC trend chart with the configured band.

**States:** loading, empty (designed, never fake), error with retry, success toasts. Accessibility: semantic HTML, labels, focus rings, keyboard navigation, AA contrast, chart data also available as a table.

---

## 18. Testing and acceptance [M]

- **Backend (pytest):** auth; RBAC; parameterised IDOR across all resources; CRUD; FAO-56 math; hydro balance; weather online (mocked HTTP), offline fallback, stale, invalid response; logic (parser, CNF, TT-entails, DPLL); FC/BC (including missing data); conflict resolution; KB validation conflict detection; chatbot intents AR/EN and disambiguation; A* = UCS optimality property; CSP feasible/infeasible; analytics on empty DB; alerts dedupe. Edge cases: no weather, stale weather, missing stage, zero area, unauthorized farm/company, empty DB, no hydro records, insufficient water, infeasible allocation.
- **Frontend (Vitest + Testing Library):** login form, protected route, dashboard empty state, recommendation card, chatbot rendering, RTL toggle.
- **QA gate:** `pytest`, `ruff`, `mypy` (core AI packages), `npm run lint`, `npm run typecheck`, `npm test`, `npm run build`, `alembic upgrade head` on a fresh PostgreSQL, `docker compose up`.

---

## 19. DevOps and developer experience [M]
`docker-compose.yml` (postgres, backend running migrations on start, frontend served by nginx with an `/api` proxy). `.env.example` only. `.gitignore`. A VS Code workspace with `.vscode/launch.json` (FastAPI debug, Vite), `tasks.json`, `extensions.json`. Cross-platform run scripts (`scripts/*.ps1` and `scripts/*.sh`). The README Quick Start has a working path in ≤ 5 commands.

---

## 20. Deliverables (three separate outputs)

1. **Code package:** `WO-Water-Optimization/` with backend, frontend, docker, scripts and tests. It contains no `.env`, `node_modules`, `.venv`, caches or local DBs.
2. **Documentation package:** `docs/` with architecture, database, api, ai, knowledge-base, inference, search, csp, hydroponics, weather, security, deployment, testing, traceability. Plus `docs/uml/`: 11 diagrams as Mermaid sources (high-level architecture, use case, core class, hydroponics class, water class, weather service, KB-AI, chatbot sequence, irrigation flow, land-distribution search flow, ER), black/white with WO green accents.
3. **Presentation:** a 16-slide deck (Hero, Challenge, Solution, Objectives, Overview, Architecture, Soil, Hydroponics, Weather+Offline, KB-AI, Chatbot, Land Distribution, Dashboard, Evidence/Impact, Security & Roles, Conclusion). It has minimal text, diagrams and real screenshots. **Every statistic is cited** (FAO AQUASTAT / UN-Water / UNESCO WWDR). External evidence is never turned into a WO guarantee.

---

## 21. Phases (each ends with its AC passing)

| Phase | Scope | Priority |
|---|---|---|
| 1 | Repo, Docker, FastAPI, React, Alembic, CI scripts | M |
| 2 | Auth, roles, companies, farms, isolation + IDOR tests | M |
| 3 | Crops reference (FAO-56), plantings, water records, calculations | M |
| 4 | Logic module, KB, perception, FC/BC, explanations, validation | M |
| 5 | Weather provider + fallback | M |
| 6 | Smart irrigation, alerts, recommendations | M |
| 7 | Hydroponics (balance, ranges, rules) | M |
| 8 | Chatbot NLU AR/EN | M |
| 9 | Land distribution search + comparison | M |
| 10 | Analytics, dashboard, impact | M |
| 11 | CSP scheduler, Logic Lab, KB editor | S |
| 12 | UI polish, RTL, a11y, animations | S |
| 13 | Docs, UML, presentation | M |
| 14 | QA gate, E2E flow, packaging | M |

---

## 22. Definition of Done and final report
Run the E2E flow: register → login → company → farm → planting → water record → calculation → hydroponic system → hydro record → weather (fresh or cached or unavailable) → irrigation recommendation → chatbot question → analytics → land distribution → authorization check → logout/login. Then report: project path, ZIP paths, backend/frontend/DB/tests/Docker status (verified or not, with reason), implemented modules, known limitations, and exact run commands. Never claim anything you did not verify.
