# Progress

## Status
- T00 to T18 are done. Next task: T19 (`MetricsCalculator`). 685 tests pass, ruff is clean.

## Done
- T18: `WalletLedger` (prepaid), `SettlementCalculator` and `HourSettlement` (sellers earn for energy sent, buyers pay for energy delivered plus the fee, the network keeps the difference and shows it), `NetworkTradeMatcher` with `CableFlowEstimate`, `CableFlowReading` and `TradeResult`. The 30 Wh hand case reproduces (R0.06, R0.015, R0.075). The matcher balances energy exactly, respects converter ratings, cable current and the voltage band, and agrees with the full flow solver on random trees. A 50,000-house hour runs in well under a second. Found while testing: on a 12 V bus voltage sag, not cable current, is what limits trade, so the matcher cuts trades for both. Two mutation survivors accepted: the first guess of the buyers' share, and a guard for a zero stress reading (neither changes the answer).
- T17: `StandaloneShadowFleet` (each house run alone in step with the real run, same dispatch rules), battery helpers (`deliverable_above`, `charge_needed_to_reach`, `copy`), and trading policies behind one `TradingPolicy` interface: `SurplusOnlyPolicy`, `SellerGuaranteePolicy`, `UnrestrictedPolicy`. Checked by hand on the reference battery and by a random 40-house, 48-hour play-through: with the guarantee no battery ends an hour below its shadow, and the same test fails for the unrestricted policy. Mutation checks found one gap (discharge power already used, in the guarantee); covered. Decision: solar is sold before battery energy. Open point for T20: the real run must split an hour into serve own load, trade, then charge with unsold solar; the current one-step dispatch will get a two-stage form then.
- T16a: Electrical feasibility (added at your request). `NetworkTopology.cumulative_from_root`, `RadialFlowSolver` (forward-backward sweep, constant-power nodes, all hours at once) with `RadialFlowResult`, `ElectricalLimits`, `ConverterModel.exceeds_rating`, `FeasibilityReport`, `ComplianceReminders` and `NetworkFeasibilityChecker`. Tests: a hand-worked two-node circuit (quadratic formula), Kirchhoff current law, Ohm's law and energy conservation on random trees, and a 100,000-house star in a few seconds. Limits: bus voltage 12 V, 5% voltage band and 50 V extra-low ceiling are placeholders (D9). Mutation checks found five test gaps (rating boundary, cable boundary, hour counts, worst-node naming, junction power); all fixed. Accepted survivors: the clamp that stops a divide by zero in a collapsed hour, and the skip when no hour converged (both give the same report).
- T16: Layout builders. `TreeAssembler` (links to rooted network, shared by all), `StarLayoutBuilder`, `ChainLayoutBuilder`, `TreeLayoutBuilder` (via `MinimumSpanningLinks`, Delaunay then MST, handles lines, duplicates and 100,000 houses), `RingLayoutBuilder` (opens the far link, keeps it as a paid-for spare), `ClusterLayoutBuilder` (trees inside clusters plus bridges) and `UserDrawnLayoutBuilder` (exact tree, or loops kept as spares, plain errors for gaps and bad house numbers). Added scipy, a route factor and a minimum cable length (all placeholders, D2a). Mutation checks found three test gaps (duplicate house positions, ring seam wrap-around, index equal to house count); all fixed. One survivor accepted: a one-house cluster check that is equivalent either way.
- T15: `TreeLevels` (parent list into levels, with plain errors for no root, two roots, loops and missing parents) and `NetworkTopology` (path to root, segments on a path, visit order leaves first, subtree sums and segment flows for a whole table of hours in one pass, an approximation note for flattened rings). Star, chain and tree checked by hand. A 5,000-deep chain and a 100,000-house star are tested. Mutation checks found one gap (root not the first node); covered.
- T14: `ConverterModel`: flat efficiency, power rating, standby energy, input needed for a delivery. Numbers can be one value or one per house (arrays broadcast over hours and houses). Hand check: two converters at 0.9 deliver 0.81. All numbers are placeholders (D8). Mutation checks caught every change.
- T13: Cables. `CableType` (resistance, loop resistance, loss, drop, cost), `CableCatalogue` (ordered list, columns of numbers, cheapest-first order for the size selector) and `CableSegmentSet` (loss, drop, loading, limit flags and cost for N segments in one array operation, with a copy-on-change way to switch every segment to one cable). Hand calculation: 10 A over 100 m of 2.5 mm2 copper (no warm factor) drops 13.76 V and loses 137.6 W. All table numbers except the resistivities are placeholders (assumption D3a). Mutation checks caught every change.
- T12: Locations. `HouseLocations` (positions, flat-map distances in metres, vectorised), `CommunityLocationImporter` (csv or Excel, plain errors with row numbers), `LocationFileError`. The csv and Excel loading and the error message were pulled out of the demand code into `TabularFileReader` and `FileProblemsError` so both uploads share them. A mutation check found the same-position message was not tested closely enough; fixed. Decision: houses pair with the village by row position, the cohort column is optional, and a 20 km span limit (placeholder) catches typing errors.
- T11: Uploaded demand. `DemandLayout` (wide and long classes), `DemandTableChecker`, `UploadedDemandTable`, `DemandFileReader` (csv and xlsx), `UploadedDemandSource` (same interface as synthetic demand, so it replaces the sliders) and `DemandTemplateWriter` (csv or Excel with a Read me sheet). Errors are collected and listed with row, house and time. Decision: the file format is unknown, so two common layouts are supported and more can be added as classes. B5 was corrected: energy in finer rows is added up, not averaged. `openpyxl` was added for Excel. Mutation checks found two test gaps (negative-number and kWh size check); both are covered now.
- T10: Solar sources. `SolarProfileSource` (interface), `ClearSkySolarSource` (calculated, labelled), `PvgisTypicalYear`, `PvgisCache`, `PvgisDownloader` (fetcher is passed in, so tests never go online) and `CachedPvgisSolarSource`, plus `choose_solar_source`. A source returns one series per village and hands the engine a no-copy (hours, houses) view. `TimeAxis.hours_in_days` was moved out of the demand source so both sources share it. Mutation checks caught every change except a tiny term in the sun-position formula (0.0009 rad), which is smaller than any hourly result can show. PVGIS format is checked against its documentation only; the first real download must be looked at by eye.
- T09c: Each house has its own habit probabilities (a Dirichlet draw around the mix, scaled by the slider and a placeholder habit concentration). Daily routine is drawn from them, still depending only on the seed and the day number, so chunked runs match whole runs. Habits are cached per village size. The old test that every house varies over 20 days now says most houses vary. 100,000 houses for 30 days takes well under 3 seconds.
- T09b: Routines are now lights and phone only. TV owners add a per-routine TV extra and fridge owners add a flat hourly fridge load, then the load size slider scales the total. `RoutineLibrary` carries the extra numbers (all in `defaults.py`, PLACEHOLDER). The routine `late_tv` was renamed `late_evening` because it no longer contains the TV. A mutation check found a test gap (TV extra always using the typical routine), so a test was added for it.
- T09a: Cohorts have fridge and TV ownership percentages. `HousePopulation` holds who owns what and the builder hands out owners in exact per-cohort counts, seeded, with fridge and TV chosen independently. Demand does not use it yet (T09b). Also T00: ruff rule PLR1711 turned off because it deleted the explicit returns the style needs.
- T09: `RoutineLibrary`, `DailyRoutineSampler`, `DemandProfileSource` and `SyntheticDiverseDemandSource`. Two sliders (routine spread and load size spread), a routine picked per house per day, repeatable by seed, identical whether run whole or in chunks of days, and a house keeps its demand whatever the village size. A 2,000-house year takes about 0.15 seconds. Five deliberate bugs were each caught by the tests.
- T08: `apportion` (largest remainder rounding), `HousePopulation` (all houses as arrays; fleets, cohort questions and stratified samples) and `CohortPopulationBuilder` (shares to houses, repeatable by seed). 100,000 houses build in well under a second. Five deliberate bugs were each caught by the tests.
- T07: `StudySettings`, `CohortSpecification` and `TariffSettings` (frozen, validated, unknown settings refused), `plain_problems` turns errors into plain sentences, new slider and seed defaults. Settings survive a JSON save and load. `CostAssumptions` waits for T26 and `StudySummary` for T19.
- T06: regression fixture `prototype_standalone_cases.json` (five scenarios, up to 8 houses for a week) made by running the verified prototype once. The new engine matches it hour by hour for every series. The last scenario makes the 50 W charge and 100 W discharge limits bind, so removing either limit makes the comparison fail.
- T05: `HourlyDispatchEngine` and `DispatchResult`: solar, then battery, then unmet; spare to battery, then curtailment, for every house at once. Hourly energy balance is checked and the run stops at the first failure. Hour-by-hour detail is kept only for chosen houses; totals cover everyone. Checked by hand cases, a two-house independence test, a 60-house random run, and three deliberate bugs that the tests caught.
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
- Run history is saved in SQLite on your laptop until a paid Render plan with a persistent disk is chosen (ASSUMPTIONS G2).

## Working method
- One branch per task, always created from an up-to-date `main`.
- One pull request per task, merged with a rebase merge so history stays in a straight line.
- Tests and lint must pass before merging. The next task starts only after the merge.

## Assumptions
See `ASSUMPTIONS.md` for the full list with reasons.

## Notes for later tasks
- Starting the first day at the first solar hour (ASSUMPTIONS C2) is applied when the study assembles its inputs (T20), by trimming the time axis. The engine itself runs whatever hours it is given.
- The engine takes demand and solar as (hours, houses) arrays. For very large villages the study will feed it in chunks of days (T22).

- Hand calculations kept from the prototype, to be used as test cases when their tasks arrive:
  - T18 trade settlement: a lossless 30 Wh trade at R2/kWh credit and R0.5/kWh fee gives seller credit R0.06, fee R0.015, buyer debit R0.075.
  - T14 converters: a 0.9 efficient converter at each end gives delivered / sent = 0.81.
  - T13 cables: loss is I squared times R, with loop resistance 2 x length x resistance per metre.
- `BatteryFleet` takes one efficiency and one set of power limits for the whole fleet, and a capacity per house. If cohorts need different efficiencies or limits, make them per-house arrays when that task needs it.

- All houses still share the same routines until T09b (appliances) and T09c (habits) are done. Those replace the idea of a per-cohort demand scale.

## Open questions
- Format of the community's demand data, once it is collected.

## Blocked
- Nothing.
