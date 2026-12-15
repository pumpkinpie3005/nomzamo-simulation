# Specification (draft for approval)

Drafted from our conversation and the Aswat, Cronje and van Wyk paper (Energy for Sustainable Development 92, 2026). Assumptions and the reasons for them are in `ASSUMPTIONS.md`. Class design is in `ARCHITECTURE.md`.

## 1. Question to answer
Is it cheaper to meet a service target by upgrading each house's own solar and battery, or by linking houses with a low-voltage DC peer-to-peer network? If linking wins, which cable size, material and bus voltage gives the lowest annualised cost within electrical limits?

## 2. The village
- About 400 households (design for 2,000 and up to 100,000), each with a 12 V DC picogrid: PV, battery and loads.
- No Eskom grid, no outside market. All energy comes from village solar. All DC, no inverters.
- Paper facts: 500 W maximum per picogrid, 90 Wh storage and 237 Wh generation for a Tier 2 unit, appliance powers in the paper's Table 3. Defaults are PLACEHOLDER until engineers confirm them.

## 3. Inputs
- Community: households (location, cohort) from one file, or generated.
- Cohorts: share of houses, PV size, battery size, routine mix.
- Demand: uploaded data (overrides sliders), NESSI:RAMP workbooks, or synthetic with two diversity sliders.
- Solar: PVGIS by location (cached), or clear-sky fallback.
- Network: a layout the user picks (star, chain, ring, tree, clusters with a bridge) or draws.
- Prices: solar and non-solar tariffs (R/kWh), network fee, equipment and cable costs, lifetimes, discount rate.
- Service target: allowed unmet demand.

## 4. What the engine does
1. Builds the population from cohorts with a seed.
2. Each hour, for every house: solar serves load, then the battery, then unmet demand. Surplus charges the battery, then is curtailed.
3. Houses with spare energy sell along the network to houses that need it, within cable current and voltage-drop limits and converter limits. Cable loss is I squared R.
4. Settlement: buyers pay for delivered energy, sellers earn revenue, plus a network fee.
5. Compares with the same houses running alone.
6. Reports energy balance, unmet demand, losses, cost and the effect on each house.

## 5. Decisions the tool supports
- Size PV and battery per cohort for lowest annualised cost at the service target.
- Compare the layouts the user supplies.
- Choose cable size and material for a layout.
- Controller benchmark on 10 to 20 houses to show how far simple rules are from the ideal.

## 6. Outputs
- A plain-sentence answer and warnings in plain words.
- Charts for a sample of houses.
- An Excel workbook with an Inputs sheet (settings, seed, software version, date), summaries and hourly detail for a sample.

## 6a. Run history
- Every run is saved automatically under its project (community) with a name, date, settings, seed and software version.
- A "Past runs" page lists them. You can open one, compare two, re-run it with changes, rename it or delete it.
- Saved runs keep the headline results and a sample of hourly detail. Full hourly data is regenerated on request from the saved settings and seed.

## 7. Quality rules
- Energy balance holds in every hour for every house.
- No hard-coded engineering values. Defaults only in `defaults.py`.
- Engine has no web imports. The browser calls the API only.
- Tests need no internet. Results are reproducible from the seed.
- Target scale: 400 houses for a year in seconds on a laptop; 2,000 in under a minute (to be measured in T22).

## 8. Out of scope for version 1
- Choosing cable routes automatically.
- Exact solutions for ring and mesh layouts (approximated and labelled).
- Grid connection, inverters, AC.
- Historical WebURBS parity.
