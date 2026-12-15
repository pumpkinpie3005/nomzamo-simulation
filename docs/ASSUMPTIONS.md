# Assumptions and rules

Every assumption or rule the simulator makes is written here in plain English, with the reason. If you change one in the code, change it here in the same commit. Numbers marked PLACEHOLDER are not real data and must be replaced before results are used for decisions.

Each entry has: **Rule**, **Why**, **What it affects**, **How to change it**.

## A. Time, units and money

### A1. One step is one hour
- **Rule:** The simulation moves forward one hour at a time. Power in watts held for one hour equals energy in watt-hours.
- **Why:** The brief asks for hourly trading, and hourly data is what the demand tools and solar data give. It keeps the maths simple and checkable.
- **Affects:** Everything. Finer data (for example 15 minutes) is averaged to hours and the user is told.
- **How to change it:** The time step is a setting in one place, not repeated in the code.

### A2. SI units inside, friendly units on screen
- **Rule:** Inside the engine: watts, watt-hours, volts, amps, ohms, metres. Screens and Excel show kWh and R/kWh where people expect them.
- **Why:** Mixed units cause silent errors. One unit system inside avoids that.
- **Affects:** All calculations and every number a user types or reads.
- **How to change it:** Conversions happen only at the edges (settings in, summaries out).

### A3. All money is in South African rand (R)
- **Rule:** Every price, cost and tariff is in rand. No euros anywhere.
- **Why:** The village and the engineers are in South Africa.
- **Affects:** Tariffs, equipment and cable prices, the answer sentence, Excel.
- **How to change it:** Not planned. Prices themselves are editable.

### A4. Time zone is South African Standard Time
- **Rule:** Hours of the day mean SAST (UTC+2), with no daylight saving.
- **Why:** South Africa does not use daylight saving. Evening and morning habits follow local time.
- **Affects:** Solar timing and daily routines.
- **How to change it:** Time zone is a study setting.

## B. Households and demand

### B1. Houses are generated from cohorts, not typed one by one
- **Rule:** The user says "20% of houses have this PV and battery". The builder expands that into individual houses using a seed.
- **Why:** Nobody can enter 400 or 100,000 houses by hand, and the same seed gives the same houses again.
- **Affects:** Population building and every later result.
- **How to change it:** Edit the cohort shares and sizes, or upload a file with one row per house.

### B2. Uploaded demand data overrides the sliders
- **Rule:** If the user uploads measured or RAMP demand for the community, the diversity sliders are not used.
- **Why:** Real data is better than an approximation. The sliders exist for communities where no data has been collected yet.
- **Affects:** Demand source choice.
- **How to change it:** Remove the upload and the sliders apply again.

### B3. Two diversity sliders
- **Rule:** One slider controls how spread out household routines are (bedtime, TV use). A second controls how different household load sizes are.
- **Why:** The two are different things. Routines decide when energy is wanted, load size decides how much.
- **Affects:** Synthetic demand only.
- **How to change it:** Move the sliders. Many random seeds give a mean and a spread.

### B4. Behaviour changes day to day
- **Rule:** Each house picks its routine each day. One day it watches TV late and sells nothing, another day it sleeps early and can sell.
- **Why:** Fixed routines would make trading look more predictable than it is.
- **Affects:** Demand profile and how much is available to sell.
- **How to change it:** Through the routine-spread slider.

### B5. Demand data is hourly only
- **Rule:** The demand format is not known yet. The tool accepts several layouts, shows a plain-English preview, and checks them. Finer data is averaged to hours.
- **Why:** The community has not been surveyed yet.
- **Affects:** Upload step.
- **How to change it:** A blank template workbook is provided; new layouts are added as new reader classes.

