# CLAUDE.md — Nomzamo P2P Microgrid Simulator

Read this file first in every session. Full detail is in `docs/SPEC.md`. The work queue is `docs/TASKS.md`.

## What this project is
This is a planning and optimisation tool for an off-grid village, Nomzamo Agri-Village near Ermelo, South Africa, with about 400 households. Each household runs a 12 V DC Peco Power "picogrid" (solar panel + battery + loads). We want to know whether it is cheaper to meet a service target by upgrading each house's own solar and battery, or by linking houses with a low-voltage DC peer-to-peer (P2P) network. If P2P wins, we want the cable size and bus voltage that do it at the lowest annualised cost while keeping transfer losses acceptable.

The village has NO connection to the Eskom grid. There is no external market and no grid import or export. Every unit of energy comes from solar panels in the village. The whole system is DC: never add AC networks or inverters.

## Non-negotiable rules
1. **Work one task at a time, in order .** Do not start task N+1 until all tests for task N pass.
2. **Write tests first or alongside the code.** Every task has acceptance tests. Run `uv run pytest -q` before each commit.
3. **Commit after every task that passes**, with the message `T<id>: <short summary>`. Never commit code that fails tests.
4. **Update `docs/PROGRESS.md`** after each task: what was done, test count, decisions made, open issues.
5. **When something is ambiguous, pick the simplest sensible option.** Record it under "Assumptions" in `docs/PROGRESS.md` and move on. Do not stop to ask.
6. **If you are stuck on the same failing test after 3 real attempts,** record the blocker in PROGRESS.md, mark the task BLOCKED, and stop. Do not weaken or delete tests to make them pass.
7. **Never hard-code an engineering parameter.** Every voltage, resistance, cost, efficiency and limit comes from config or the database and can be edited by the user. Defaults live in `backend/app/defaults.py`. Each one is labelled `PLACEHOLDER` with a source comment where we have one.
8. **Use SI units internally:** W, Wh, V, A, Ω, m, mm², hours. Money is in ZAR. Convert only at the UI edge.
9. **Tests must not need the internet.** Network fetches (PVGIS) are cached to `data/cache/`, and tests use fixtures in `backend/tests/fixtures/`.
10. **Keep the core engine pure Python with no web imports** (`backend/app/engine/`). The API layer only calls the engine.

## Stack
- Python 3.11+, managed with `uv`
- Optimisation: `linopy` with the `highspy` (HiGHS) solver. LP only. No MILP unless a task says so.
- Data: `pandas`, `numpy`, `pydantic` v2
- Demand: `rampdemand` (RAMP), plus our own synthetic generator
- API: FastAPI. Database: SQLite via SQLModel. Long solves run as background jobs.
- Frontend (later phases): React + TypeScript + Vite, Leaflet (map), Recharts (charts)
- Lint: ruff. Tests: pytest (backend), vitest (frontend)

## Layout
```
backend/app/engine/      # pure model: profiles, network, optimise, simulate, settle, metrics
backend/app/api/         # FastAPI routes
backend/app/db/          # SQLModel tables
backend/app/defaults.py  # all default parameters (PLACEHOLDER-labelled)
backend/tests/           # pytest; fixtures/ holds cached profiles
frontend/                # React app (Phase 5+)
data/cache/              # cached PVGIS / RAMP outputs (gitignored)
docs/                    # SPEC, TASKS, PROGRESS
```

## Commands
- `uv sync`: install
- `uv run pytest -q`: all tests
- `uv run ruff check . && uv run ruff format .`
- `uv run uvicorn backend.app.api.server:create_default_app --factory --reload`: API (Phase 4+)
