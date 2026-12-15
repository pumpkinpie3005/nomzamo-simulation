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


