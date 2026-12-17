# Nomzamo P2P Microgrid Simulator: proposed architecture (draft for approval)

Status: DRAFT for review. Nothing in this file is built yet. Decisions you have confirmed are listed in section 10.

## 1. What the tool must answer

For a village with no grid, is it cheaper to meet a service target by upgrading each house on its own (more solar, bigger battery), or by linking houses with a low-voltage DC network? If linking wins, which cable size, material and voltage is cheapest while staying inside electrical limits?

## 2. Design principles (and the reason for each)

| Principle | Reason |
|---|---|
| Each class has one job that can be said in one sentence without "and" | Small classes can be tested alone and changed without side effects |
| The coordinator only calls other classes in order; no maths, no loops | A coordinator that calculates becomes a god class |
| Composition by default; inheritance only for interchangeable variants | A house is not a kind of battery, but "a star layout" and "a ring layout" are both layout builders |
| Behaviour lives with its data | Avoids the anemic data classes in the first prototype |
| Few plain data classes, only at the edges (settings in, summaries out) | Data classes at the edges are values, not entities |
| Simulation runs on arrays (one object holds all houses), not on one object per house | Needed for 2,000 to 100,000 houses |
| No hard-coded engineering numbers; defaults live in one file, each labelled PLACEHOLDER | The engineers must be able to change every number |
| The engine has no web code; the browser can only call the API | The UI cannot break the engine and the engine can run anywhere |
| Functions stay short (about 20 lines) and avoid nested loops | Easy for students to read |

## 3. The layers

1. Web app (React). Talks only to the API.
2. API (FastAPI). Receives settings, starts background jobs, returns results.
3. Coordinator. Runs one study from start to finish.
4. Build the community. Turns a few settings into thousands of houses and a network.
5. Simulate. Hour-by-hour energy flow, trading and money.
6. Decide. The optimisers and layout comparison.
7. Report. Metrics, storage and Excel.

## 4. Class catalogue

### 4.1 Settings (the only plain data classes, validated with pydantic)
| Class | Holds |
|---|---|
| `StudySettings` | Which community, which layouts, service target, diversity, seed, simulation period |
| `CohortSpecification` | Share of houses (%), PV size, battery size, routine mix |
| `CostAssumptions` | Equipment and cable prices, lifetimes, discount rate |
| `TariffSettings` | Solar and non-solar price (R per kWh), network fee |
| `StudySummary` | Final numbers returned to the user |

### 4.2 Coordinator
| Class | Job | Key functions |
|---|---|---|
| `CommunityStudy` | Runs one study: build, simulate, settle, summarise, save | `run(study_settings)` |
| `LayoutComparisonStudy` | Runs `CommunityStudy` once per layout and compares | `compare(study_settings, layouts)` |
| `SizingStudy` | Runs the sizing optimiser, then a `CommunityStudy` with the result | `run(study_settings)` |

### 4.3 Build the community
| Class | Job | Key functions |
|---|---|---|
| `CohortPopulationBuilder` | Expands "20% have this PV and battery" into thousands of houses, repeatable with a seed | `build(cohort_specifications, house_count)` |
| `HousePopulation` | Holds all houses as arrays and owns their questions | `count_in_cohort()`, `select_sample()` |
| `PvFleet` | PV size of every house | `output_for(solar_factors)` |
| `BatteryFleet` | Charge state and limits of every house's battery | `charge(energy)`, `discharge(energy)`, `state_of_charge()` |
| `DemandProfileSource` (abstract) | Gives hourly demand for every house | `demand_for(population, time_axis)` |
| `SyntheticDiverseDemandSource` | Builds demand from routines; the diversity slider controls how spread out they are | same |
| `UploadedArchetypeDemandSource` | Samples from a small library of uploaded NESSI:RAMP profiles | same |
| `DailyRoutineSampler` | Picks each house's routine each day (TV night or early bed) | `sample_day(population, day)` |
| `SolarProfileSource` (abstract) | Gives hourly solar for each house | `solar_for(locations, time_axis)` |
| `PvgisSolarSource` | Reads PVGIS data, cached on disk | same |
| `ClearSkySolarSource` | Fallback calculated sun curve | same |
| `CommunityLocationImporter` | Reads one file with a row per house (location, cohort) | `read(file)` |
| `TimeAxis` | Hours, dates, South African time | `hour_count`, `date_of(hour)` |

### 4.4 Network
| Class | Job | Key functions |
|---|---|---|
| `LayoutBuilder` (abstract) | Builds a network from house positions | `build(population)` |
| `StarLayoutBuilder`, `ChainLayoutBuilder`, `RingLayoutBuilder`, `TreeLayoutBuilder`, `ClustersWithBridgeLayoutBuilder` | One layout each, the last being the layout drawn in the Aswat paper | same |
| `UserDrawnLayoutBuilder` | Builds from segments the user draws or uploads | same |
| `NetworkTopology` | Which house hangs on which cable segment; the order to visit them | `path_to_root(house)`, `segments_in_visit_order()` |
| `CableCatalogue` | Cable materials and sizes with resistance and price | `option_for(material, area)` |
| `CableSegmentSet` | Length and chosen cable of every segment | `voltage_drop(currents)`, `power_loss(currents)`, `within_limits(currents)` |
| `ConverterModel` | Converter efficiency and standby draw | `delivered_power(input_power)` |


### 4.5 Simulate
| Class | Job | Key functions |
|---|---|---|
| `HourlyDispatchEngine` | Each hour: solar to load, then battery, then unmet; for all houses at once | `step(hour)` |
| `StandaloneShadowFleet` | Runs the same houses with no network in step with the real run | `step(hour)`, `state_of_charge()` |
| `TradingPolicy` (abstract) | Decides how much each house may sell this hour | `sellable_energy(hour_state)` |
| `SellerGuaranteePolicy` | A seller's battery never drops below what it would hold alone | same |
| `SurplusOnlyPolicy` | Sell only spare solar, never battery | same |
| `LocalFirstTradeMatcher` | Matches sellers and buyers nearest first, per price tier, within each cable's room, charging buyers for the loss | `match(solar_offer, storage_offer, wanted)` |
| `SettlementCalculator` | Money: sellers earn for energy sent, buyers pay for energy sent on their behalf plus the fee | `settle(trade_result)` |
| `WalletLedger` | Prepaid credit per house | `debit(house, amount)`, `credit(house, amount)` |

### 4.6 Decide
| Class | Job | Key functions |
|---|---|---|
| `CohortSizingOptimiser` | Chooses the cheapest PV and battery size per cohort (a linear programme) | `optimise(cohort, targets)` |
| `CableSizeSelector` | Chooses the cheapest cable that stays inside limits | `select(network, currents)` |
| `LayoutComparer` | Ranks the layouts you supplied by annualised cost | `rank(study_results)` |
| `ControllerBenchmark` | Small-cluster ideal solution, used to measure how far the rules are from ideal | `gap(small_cluster)` |

### 4.7 Report and storage
| Class | Job | Key functions |
|---|---|---|
| `MetricsCalculator` | Unmet demand, losses, cost, seller harm, per-house and per-cohort | `summarise(...)` |
| `ResultRepository` (abstract) | Saves, loads and lists studies per project (the run history) | `save(summary)`, `load(study_id)`, `list_runs(project)`, `delete(study_id)` |
| `SqliteResultRepository` | SQLite version; Postgres version can replace it later | same |
| `ExcelReportWriter` | Writes the workbook for a study | `write(summary, file_path)` |
| `ProjectRepository` | Many communities as separate projects | `create(name)`, `list()` |

### 4.8 API and web
| Class or module | Job |
|---|---|
| `StudyRoutes` | Start, check progress and fetch results |
| `ProjectRoutes` | Create and list communities |
| `BackgroundJobRunner` | Runs long studies away from the web request |
| React app | Forms, charts, results; calls the API only |

## 5. Inheritance versus composition

Inheritance (interchangeable variants behind one interface): `DemandProfileSource`, `SolarProfileSource`, `LayoutBuilder`, `TradingPolicy`, `ResultRepository`.

Composition (the whole is made of parts): `HousePopulation` has a `PvFleet`, a `BatteryFleet` and demand; `NetworkTopology` has a `CableSegmentSet`; `CommunityStudy` has its collaborators handed in.

## 6. Where an optimiser is used

| Where | Optimiser | What it decides | Why this choice |
|---|---|---|---|
| PV and battery size per cohort | Linear programme using `linopy` with the HiGHS solver | Solar watts and battery watt-hours per cohort that minimise annualised cost while meeting the service target | The energy balance and limits are all straight-line equations, so the answer is exact and fast. HiGHS is free and reliable. One representative house per cohort keeps it small |
| Cable size and material per segment | A simple stepwise search over the catalogue (not an LP) | Cheapest cable that stays inside current, voltage-drop and loss limits | Cable options are a short list and the limits depend on current, so a search checked against the limits is clear and easy to explain |
| Layout choice | No optimiser; simulation of each layout you supply | Which supplied layout gives the lowest annualised cost | You asked that layouts are given, not generated |
| Controller check on 10 to 20 houses | Linear programme (HiGHS) | The ideal hourly dispatch | Measures how far the simple rules are from the ideal; not used for large communities |

What is minimised: total annualised cost in rand (equipment spread over its life plus cable cost), subject to unmet demand within the service target, energy balance, battery and cable limits, and, by default, no house worse off than it would be alone.

## 7. Time complexity (N houses, H hours)

| Step | Aim | Note |
|---|---|---|
| Build population | O(N) | Done once |
| Dispatch | O(N x H) | Loop over hours, array operation across houses |
| Seller guarantee | O(1) per house per hour | Compares with the shadow fleet |
| Trade matching on a cable tree | O(N) per hour | Sum up the tree, then allocate down; checks each segment once |
| Settlement | O(trades) | |
| Memory | O(N) state plus a sample of hourly detail | Full N x H arrays are never held |
| Sizing optimiser | O(cohorts x H) | Cohorts, not houses |

Measured on 17 December 2026 (see PROGRESS, T22): a whole year with trading takes 17 s for 400 houses, 31 s for 2,000 and 101 s for 10,000, in about 50 to 115 MB, so cost per hour grows a little slower than the number of houses. Rings and meshes need a simplified flow rule and will be labelled as an approximation.

## 8. Front end (plain language)

Six steps:
1. Community: name, upload one file with a row per house, or generate.
2. Households: cohorts as sliders ("20% of houses have a 1-panel, 122 Wh system"), plus "How different are your neighbours?" (very similar, mixed, very different).
3. Network: pick a picture (star, chain, ring, tree, clusters with a bridge) or draw your own.
4. Prices: tariffs, cable and equipment costs, each with a unit and a placeholder note.
5. Run: progress bar, runs in the cloud.
6. Answer: one plain sentence ("Linking houses costs R X more or less per year than upgrading each house alone"), warnings in plain words (for example "3% of houses would lose power sometimes"), then charts and an Excel download.

Every field has a short help text and a sensible default. Engineering detail is under an Advanced section.

## 9. What a corporate team would also consider

- Reproducibility: seed, settings and software version stored with every result
- Model validation: compare with measured data; sensitivity and uncertainty runs (many random days)
- Testing: unit, property, regression and performance tests in an automatic pipeline
- Observability: logs, metrics and error tracking
- Security: login, roles, secrets, one community invisible to another user
- Privacy: house locations are personal data under POPIA (South Africa)
- Cloud cost and capacity: queue, workers, limits per user
- Backup and recovery
- Versioning: saved projects keep working when the model changes
- Documentation: decision records and a user guide
- Licences of the libraries used (RAMP, PVGIS terms)
- Battery ageing and replacement, demand growth, inflation
- Cable faults and resilience; protection and safety standards for DC
- Social factors from the paper: trust, ownership, who pays for shared assets


## 10. Decisions confirmed and open questions

Confirmed:
1. Two diversity sliders: one for how spread out routines are, one for how different load sizes are.
2. Trees are treated as exact. Rings and meshes are labelled approximations in version 1.
3. Hosting: try Render's free tier (React as a static site, FastAPI as a web service). Large runs may need a laptop or university server.
4. Uploaded community demand data overrides the sliders. Sliders are for approximation when no data has been collected.
5. Optimiser minimises total annualised cost at a service target and only evaluates layouts the user supplies.
6. The "no house worse off than standalone" rule is on by default.

Also decided after review:
7. Results: summary on screen, Excel for detail (see ASSUMPTIONS F1).
8. Clusters with a bridge is an approximation of the paper's Fig. 21(a) (F2).
9. The cohort-level `CommunitySizingOptimiser` is built after the core engine (F3).
10. Code style follows `CODE_STYLE.md`.

Still open:
- Format of the community's demand data, once it is collected.
