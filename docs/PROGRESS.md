# Progress

## Status
- T00 to T04 are done. Next task: T05 (HourlyDispatchEngine). 58 tests pass, ruff is clean.

## Done
- T04: `BatteryFleet`: charge state, efficiencies, power and charge limits for every house at once. Tested by hand calculation, by a 200-hour random invariant run and by an energy in and out balance.
- T03: `PvFleet`: panel ratings for every house as one array; output is rating times solar factor, for one hour or a whole year at once. Inputs are validated with plain messages.
- T02: unit conversions (Wh, kWh, R per kWh) and `TimeAxis` (hourly, South African time, no daylight saving, day index and hour of day).
- T01: uv project, pytest, ruff set to tab indentation, `defaults.py` with every value labelled PLACEHOLDER, SOURCE or CONVENTION, and tests that enforce the labels and keep web libraries out of the engine.
- Repository created. README, CLAUDE.md and .gitignore added.
- Class diagram and run sequence diagram in `docs/diagrams/`.
- Architecture, assumptions, specification, task list and code style drafted and reviewed.

## Decisions from review
- Demand data format is unknown. Several formats are supported with auto-detect and a preview (see ASSUMPTIONS B5).
- Results: summary on screen, Excel download with the detail (see ASSUMPTIONS F1).
- Fig. 21(a) layout is an approximation because the paper gives no detail (see ASSUMPTIONS F2).
- Python style follows your `screen.cpp` habits, translated to Python (see CODE_STYLE.md).
- The cohort-level `CommunitySizingOptimiser` (T24) is included, after the core engine (see ASSUMPTIONS F3).

## Working method
- One branch per task, always created from an up-to-date `main`.
- One pull request per task, merged with a rebase merge so history stays in a straight line.
- Tests and lint must pass before merging. The next task starts only after the merge.

## Assumptions
See `ASSUMPTIONS.md` for the full list with reasons.

## Open questions
- Which persistent database to use for run history when deployed (Render free tier loses its disk on restart, see ASSUMPTIONS G2).
- Format of the community's demand data, once it is collected.

## Blocked
- Nothing.
