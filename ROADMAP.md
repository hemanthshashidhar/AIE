# AIE delivery plan

## First release

A local Python CLI submits a question to a remote LLM and reports the answer, tools used, checks passed, observed usage and elapsed time. Users can run a matched raw baseline. No GPU, model downloads or always-on services required.

| Stage | Deliverable | Exit condition |
|---|---|---|
| 0 • Foundation | Research notes, architecture, decisions and tracker | One falsifiable experiment defined |
| 1 • Measurement | Provider boundary, cost limits, benchmark runner | Reproducible raw run including malformed and failed calls |
| 2 • First enhancement | Structured arithmetic and format checks, one targeted repair | Same-model paired report including cases that got worse |
| 3 • Knowledge | Local document retrieval, then optional web search | Evaluate source support, missing evidence, stale data and injected instructions against a frozen source set |
| 4 • Adaptive control | Select direct answer, tool, repair, clarify or stop | Compare with the best fixed workflow under identical caps. Keep simpler policy on ties |
| 5 • Safe coding | Isolated execution and independent hidden tests | Demonstrate resource limits, no credentials or network, cleanup and termination before enabling generated code |
| 6 • Context and memory | Short context first, then opt-in SQLite preferences and retrieval | Test recall, corrections, deletion and isolation between users |
| 7 • Routing and learning | Second cheap model, flagship reference, offline strategy predictor | Beat hand-written rules on unseen cases after counting routing costs. Allow rollback |
| 8 • Release | FastAPI, SDK, comparison dashboard, deployment guide | Clean install, redacted logs, budget tests, reproducible report and license review |

## Decision points

If prompt changes alone deliver the same results, ship those first. If a checker rejects valid answers, log it and disable automatic repair for that category. If evidence is weak, expand the evaluation before increasing complexity.

Only investigate multiple agents when independent subtasks exist. Compare them with one agent at equal cost. Defer fine-tuning, distillation, merging and parameter expansion to a separate project requiring training access. Postpone Redis, vector services and workflow frameworks until measured failures justify them.

The long-term target of 80–90% of flagship task scores at 20–30% of its cost is exploratory. Publish per-category results and absolute differences, including unfavorable runs.
