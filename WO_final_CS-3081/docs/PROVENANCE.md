# Provenance: what is reused and what is new

**Reused from the full WO platform (built earlier, another course):** `wo/ai/` (perception, rules, inference,
explanations, logic), `wo/agronomy/`, `wo/optimization/` and the 39-rule knowledge base in
`wo/ai/knowledge_base/reference_data.py`. Only imports were changed (`app.` to `wo.`), and the database loader was
replaced by an in-memory loader (`wo/ai/knowledge_base/loader.py`). The chatbot, web API, database and frontend are left out.

**New for CS3081:**
- `wo/pipeline.py`: one-call pipeline and the input sanity layer (implausible numbers become missing data).
- `wo/baselines.py`: fixed-rule irrigation baseline and plain backtracking CSP baseline.
- `benchmarks/`: 26 labelled cases, land and CSP experiments, robustness experiment, figures.
- `demo.py`, `run_benchmarks.py`, `tests/test_pipeline.py`.

**Honest limits of the evaluation:** the expected labels of the 26 cases were written by the team from FAO-56 reasoning,
so they test that the rules follow the specification. They do not prove agronomic correctness in the field.
Crop yields in the land experiment are illustrative assumptions, not measurements.
