# Task list (draft for approval)

Work one task at a time, in order. Each task: tests first, `uv run pytest -q` passes, commit as `T<id>: summary`, update `PROGRESS.md` and `ASSUMPTIONS.md`. One branch per group of tasks. Each commit stays under 150 lines.

## Phase 1: Single-house engine
| ID | Task | Done when |
|---|---|---|
| T00 | Project docs, rules, diagrams, assumptions | You approve the spec and this list |
| T01 | Scaffold: uv, ruff, pytest, `defaults.py` with PLACEHOLDER labels | `uv run pytest -q` runs |
| T02 | Units and `TimeAxis` (hourly, SAST) | Conversion and date tests pass |
| T03 | `PvFleet` | Output matches hand calculation |
| T04 | `BatteryFleet` | A fleet of one equals a single battery; limits and efficiency tests |
| T05 | `HourlyDispatchEngine` | Energy balance holds every hour in the invariant tests |
| T06 | Regression fixtures from the earlier two-house prototype | Same answers as the prototype hand-calc cases |

## Phase 2: Build a community
| ID | Task | Done when |
|---|---|---|
| T07 | Pydantic settings classes | Bad input is rejected with plain messages |
| T08 | `CohortPopulationBuilder` | Same seed gives same houses; shares add to 100% |
| T09 | Demand sources and `DailyRoutineSampler` with two sliders | Slider extremes give measurably different spread |
| T09a | Appliance ownership per cohort (fridge, TV) with exact percentages | 25% fridge in a cohort of 240 gives exactly 60 houses |
| T09b | Appliance-aware demand: TV load only for TV owners, fridge load only for fridge owners | A house without a TV has no TV load on a TV night |
| T09c | House-specific routine habits plus day-to-day variation | Houses differ in long-run habits; village average follows the mix |
| T10 | Solar sources (clear-sky and cached PVGIS) | Tests run offline |
| T11 | Uploaded demand, blank template, validation | Several formats read; errors are plain English |
| T12 | `CommunityLocationImporter` | File with a row per house is read and checked |

## Phase 3: Network and trading
| ID | Task | Done when |
|---|---|---|
| T13 | `CableCatalogue` and `CableSegmentSet` | I squared R and voltage drop match hand calculation |
| T14 | `ConverterModel` | Efficiency and standby tests |
| T15 | `NetworkTopology` | Path to root and visit order tests |
| T16 | Layout builders (star, chain, tree, ring, clusters with bridge, user-drawn) | Each builds a valid network |
| T16a | Electrical feasibility: `RadialFlowSolver` and `NetworkFeasibilityChecker` | Kirchhoff and energy-conservation tests pass; limits reported in plain English |
| T17 | `StandaloneShadowFleet` and trading policies | Seller never below shadow charge |
| T18 | `SettlementCalculator`, `WalletLedger` | Prototype hand-calc trades reproduce (30 Wh case) |
| T18b | `LocalFirstTradeMatcher`, `TreeCapacity`, `LocalFirstPass`, `LossAttribution` | Near sellers served first; buyers pay the loss; energy balances; agrees with the full solver |
| T19 | `TradeTotals`, `HarmChecker`, `HarmReport` | Seller harm and no-house-worse-off reported as two separate checks |
| T20 | `CommunityStudy` end to end | Two-house case matches hand calculations; energy balances; twin equals the independent engine |
| T21 | `ControllerBenchmark` (LP on up to 50 houses) | Gap to ideal reported; hand cases match |
| T22 | Performance benchmarks at 400, 2,000 and 10,000 houses, and chunking of long runs | Timings recorded in `PROGRESS.md` |

## Phase 4: Decisions, storage, API
| ID | Task | Done when |
|---|---|---|
| T23 | `CohortSizingOptimiser` (linopy and HiGHS), `CostAssumptions` | Meets service target at lowest cost on test cases |
| T23b | `VillageSizer` (cohort or house sizing), `SizingVerifier` | Per-house sizing meets the target for a heavy user; cohort sizing may not |
| T24 | `PooledNetworkEstimator`, `CommunitySizingOptimiser` (cohort-level pooled LP) | Hand cases; no-trade limit equals standalone; saving never negative |
| T25 | `CableSizeSelector` | Cheapest cable inside limits; stops at first pass; loss limit pushes to thicker cable |
| T26 | `LayoutComparer`, `LayoutCost`, `LayoutRanking`, cable lifetime in `CostAssumptions` | Layouts ranked by annualised cost; linking pays only when the best layout beats standalone |
| T27 | Database and `ResultRepository` (SQLite, swappable): save, load, list, delete runs per project | Save, list and load round trip; deleting one run leaves others; projects stay apart; history survives reopening the file |
| T27b | `StudyInputs` and `CohortProfiles`: settings, population, locations and the demand and sun sources, with chunked hours and per-cohort mean profiles | Chunked run equals one-piece run; cohort means by hand |
| T27c | `LayoutSizingStage`: sizes and ranks the layouts you supply (builders, sizing, cable, comparer), with the cable-check hours chosen from the worst surplus and deficit hours | Ranking matches hand case; check hours by hand |
| T27d | `SizedStudyCheck`: applies the linked sizes to the population and runs the full hour-by-hour study on the best layout, with the harm report and service check | Balance error zero; target and harm reported |
| T27e | `StudySummary` and `StudyPipeline` (thin coordinator, saves to the history) | Summary is plain JSON; a small village runs end to end |
| T28 | FastAPI routes and background jobs | API tests pass; engine has no web imports |
| T29 | `ExcelReportWriter` with Inputs sheet; hourly sheets with demand, generation, stored energy and net (excess or deficit) per sampled house and for the whole village (F1) | Workbook reproduces a run; net equals generation minus demand in every row |

## Phase 5: Frontend and deployment
| ID | Task | Done when |
|---|---|---|
| T30 | Frontend scaffold and API client | Builds and lints |
| T31 | Community and households steps (cohort sliders, two diversity sliders) | Component tests pass |
| T32 | Network step (pictures and drawing) | Layout sent to the API |
| T33 | Prices step with units and placeholder notes | Values validated |
| T34 | Run and progress | Job status shown |
| T34b | Cancel a run (token, job state, route, Stop button) | A stopped study saves nothing |
| T35 | Answer page (plain sentence, warnings, charts, Excel) | Matches API results |
| T36 | Multiple communities as projects | Projects separate |
| T37 | Deployment (Render free tier, static site plus web service) | Smoke test passes |
| T38 | Past runs page: list, open, compare two, re-run with changes, rename, delete | Saved run reopens with identical results |
