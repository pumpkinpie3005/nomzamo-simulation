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

### B5. Uploaded demand is energy per hour, in one of two layouts
- **Rule:** The community's demand format is not known yet, so two layouts are accepted, as csv or xlsx: (1) one timestamp column and one column per house, or (2) three columns, house_id, timestamp and watt_hours (one row per house and hour). Rows may be every 5, 10, 15, 20, 30 or 60 minutes; energy within an hour is added up. Values are watt-hours, or kilowatt-hours if the engineer says so. Clock times are the village's local time. House j in the file is house j in the village, so the counts must match. The file must cover every hour of the run.
- **Checks:** Missing or text cells, repeated times, gaps, incomplete hours, negative numbers and any house above 500 Wh in an hour (the paper's 500 W picogrid limit, which usually means the wrong unit) are reported in plain English with the row, house and time. Nothing is silently fixed or filled with zero.
- **Why:** The community has not been surveyed yet, so no format can be assumed. Adding energy (not averaging) is right because each row is energy used in that interval. A hard error is safer than guessing, because a wrong demand file would give wrong answers that look right. An earlier draft said finer data would be "averaged"; that was wrong for energy.
- **Affects:** Upload step.
- **How to change it:** A blank template (csv or Excel, with a Read me sheet) is provided. A new layout is a new class that follows `DemandLayout`.

### B6. Shares are rounded to whole houses so the total is exact
- **Rule:** Each cohort gets the whole-number part of its share of the village. Houses left over go to the cohorts with the biggest fractional parts (largest remainder method). A tie goes to the cohort listed first. Counts always add up to the village size.
- **Why:** 33.33% of 101 houses is not a whole number, and plain rounding can lose or invent houses. This rule is fair, always exact and gives the same answer every time.
- **Affects:** How many houses each cohort gets. A cohort whose share rounds to zero houses is reported so the screen can warn.
- **How to change it:** The rule is one small function (`apportion`).

### B7. Houses of different cohorts are mixed through the village
- **Rule:** The builder shuffles which house belongs to which cohort using the seed, so the same seed gives the same village. This only applies when no file says which house is in which cohort.
- **Why:** With no location data yet, blocks of identical houses would make neighbours unrealistically alike and would bias network results. Uploaded locations (T12) will override this with the real positions.
- **Affects:** Layouts and trading between neighbours.
- **How to change it:** Change the seed, or upload a file with a row per house.

### B8. Samples for detailed results are spread across cohorts
- **Rule:** The houses recorded hour by hour are chosen in proportion to cohort size, and every cohort that has houses gets at least one. The choice is random but repeats with the same seed.
- **Why:** A plain random sample could miss a small cohort entirely, hiding exactly the houses an upgrade targets.
- **Affects:** Charts and the Excel hourly sheets (F1). Totals always cover every house.

### B9. Each routine has its own energy, so the routine slider changes timing and amount
- **Rule:** A late TV night uses more energy than a typical day, and an early night uses less. The routine slider (0 to 1) blends between "every house follows the typical routine every day" (0) and "routines follow the mix, drawn independently per house per day" (1).
- **Why:** Watching TV costs real energy (the paper lists a TV at 20 W), so changing the routine must change the amount as well as the timing.
- **Affects:** Synthetic demand only. Uploaded data replaces it (B2).
- **How to change it:** The routines and their mix are placeholders in `defaults.py` and can be edited or replaced by survey data.

### B10. The load size slider scales each house's total energy, and keeps the average
- **Rule:** Each house gets a size factor that multiplies all its demand. Factors follow a log-normal spread with an average of exactly 1, and the slider (0 to 1) sets the spread up to `MAX_LOAD_SIZE_SPREAD` (placeholder 0.6). A house keeps the same factor every day, and its factor does not change if more houses are added to the village.
- **Why:** The slider should change how different houses are, not how much energy the village uses in total. A log-normal spread cannot go negative and has a few big houses, as real villages do.
- **Affects:** Synthetic demand only.

### B11. Each day is drawn independently from the seed and the day number
- **Rule:** The routine each house follows on a given day depends only on the seed and the day number, never on which other days were simulated.
- **Why:** Very large villages are simulated a few days at a time. Cutting a year into chunks must give exactly the same demand as running it in one go, so a saved run can be repeated.
- **Affects:** Repeatability and large-village memory use.

### B12. Routine numbers are placeholders, not data
- **Rule:** The hourly shapes and the mix in `defaults.py` are invented numbers of a believable size (about 60 Wh a day for lights and phone, in line with the paper's smallest 86 Wh system once the TV is added), shaped like the paper's evening and early-morning peaks.
- **Why:** Nothing has been measured at Nomzamo yet. They are labelled PLACEHOLDER so nobody mistakes them for results.
- **How to change it:** Replace them in `defaults.py` or upload measured demand.

### B13. Each cohort says what share of its houses own a fridge and a TV
- **Rule:** A cohort has a fridge percentage and a TV percentage (placeholders: 15% and 40%). Exactly that share of the cohort's houses, rounded to whole houses, own the appliance. A spare half house goes to the owners. Which houses own it is chosen at random from the seed, and fridge and TV are chosen independently.
- **Why:** In real life some houses have a fridge or a TV and some do not, and a fridge changes a house's demand more than anything else (about 800 Wh a day against 86 Wh in the paper). Exact counts keep the village total predictable. Separate random streams mean changing the TV share never moves the fridge owners.
- **Affects:** Demand (from T09b), and the cohort fields on the settings page.

### B14. Routines cover lights and phone; the TV and fridge are added on top for owners
- **Rule:** Each routine (typical, early bed, late evening) is only the lights and phone. A house that owns a TV also gets that routine's TV extra (a 20 W TV, with invented hours watched). A house that owns a fridge gets a flat 27.5 Wh every hour (55 W running half the time). The load size slider scales the whole total, appliances included.
- **Why:** Ownership changes demand far more than the routine does: a fridge house uses roughly ten times the energy of a lights-and-phone house, as in the paper's 800 Wh and 86 Wh systems. Keeping appliances separate means the same routine draw gives the same day whether or not the house owns anything, so changing ownership only adds load.
- **Placeholders:** The TV hours, the 50% fridge running share and the flat fridge shape are invented. The 20 W and 55 W ratings come from the paper's Table 3.
- **Affects:** Demand, and so every sizing and trading result.

### B15. Every house has its own habits, and still varies from day to day
- **Rule:** Each house gets its own set of routine probabilities (its habits), drawn once from the seed around the village mix. On each day the house picks a routine using those probabilities. The routine slider blends between "every house is typical" (0) and "habits spread around the mix" (1). A placeholder number, the habit concentration (3.0), says how far houses stray from the mix: lower means very different houses, higher means all alike.
- **Why:** In real life everyone has different routines, and one family tends to repeat theirs. Drawing each day from one shared mix would make every house look the same over a year. With habits, the village average still follows the mix, but one house may be an early sleeper most days.
- **Repeatability:** A house's habits depend only on the seed and its position, so the first houses keep their habits when the village grows. Each day still depends only on the seed and the day number (B11).
- **Affects:** Demand, which houses fail first, and how much trading can help.

### B16. A location file has one row per house, and is checked before it is used
- **Rule:** A csv or Excel file with a latitude and a longitude for each house, plus an optional house id and an optional cohort name. Without an id, houses are numbered in row order. Houses are paired with the village's houses by row position, as with uploaded demand (B5). Distances use a flat map around the village centre, in metres. The importer reports: missing or text coordinates, coordinates off the globe (and asks if latitude and longitude are swapped), repeated house ids, two houses at exactly the same place, a wrong house count, unknown or blank cohort names, and a village wider than 20 km.
- **Why:** Real positions replace the random mixing of cohorts (B7). The flat map is accurate to a fraction of a percent over a village and is cheap for 100,000 houses. The 20 km limit is a placeholder: a typo in one digit puts a house kilometres away and would quietly ruin every cable length. Nothing is guessed or fixed silently.
- **Privacy:** Positions are personal data (E4). Error messages give row numbers, house ids and at most one out-of-range value, never a list of coordinates. Test files use made-up positions.
- **Affects:** Which houses are neighbours, cable lengths, and the village's sunshine position.
- **How to change it:** Edit the accepted headers and the span limit in `defaults.py`.

## C. Solar, battery and starting conditions

### C1. Solar comes from the house location
- **Rule:** Hourly solar for each house comes from cached PVGIS data for its location. If that is missing, a calculated clear-sky curve is used and labelled as such.
- **Why:** Location-based solar is in the brief, and tests must not need the internet.
- **Affects:** PV output.
- **How to change it:** Pick the solar source in settings.

### C2. The first day starts at the first solar hour
- **Rule:** The simulation starts at the first hour with sunshine, with the battery at its starting charge setting.
- **Why:** Starting at midnight with an arbitrary battery level distorts the first day. This was your suggestion.
- **Affects:** Day one of every run.
- **How to change it:** The start-at-first-solar-hour option can be switched off.
- **How it is applied (T39):** The run covers the same dates, but its first hours are cut off: it starts at the first hour with any sunshine on the first day (for example 05:00 at Ermelo in January), and the end of the run does not move. The Excel hourly sheets start at the same hour, so their rows match the study. If the first day has no sunshine at all, the run starts at midnight. The page does not yet have a switch for this; it is on by default.

### C3. Battery rules
- **Rule:** The battery has charge and discharge efficiency, charge and discharge power limits, and a minimum and maximum charge. It never goes outside them.
- **Why:** These are the real limits of a lead-acid or lithium pack.
- **Affects:** Unmet demand and curtailment.
- **How to change it:** All values are editable. Defaults are marked PLACEHOLDER.

### C4. Wasted solar is counted as curtailment
- **Rule:** Solar that can neither serve demand nor be stored is reported as curtailed, never silently dropped.
- **Why:** The energy balance must always add up so errors show.
- **Affects:** Reports and the energy-balance check.

### C5. Solar output is rating times a solar factor
- **Rule:** A house's PV output in an hour is its panel rating (watts at standard sunshine) times a solar factor (output per watt of panel, from the solar data). An optional extra derating fraction scales it down further, and defaults to 1.0.
- **Why:** The solar data already includes losses such as heat and wiring, so a default derating would count them twice. The option is there if engineers measure extra losses.
- **Affects:** PV output and curtailment.
- **How to change it:** Set the derating fraction (between 0 and 1) per fleet.

### C6. Battery energy is counted at the battery terminals
- **Rule:** Energy offered for charging and energy delivered on discharge are measured at the battery terminals. Losses happen inside: charging stores offered x charge efficiency, and delivering X takes X / discharge efficiency out of storage. Charge and discharge power limits apply to the terminal energy.
- **Why:** The rest of the system only sees what goes in and what comes out, so losses stay inside the battery and the energy balance is easy to check. It matches the earlier prototype, so old hand calculations still apply.
- **Affects:** Battery state of charge, unmet demand and the energy-balance check.
- **How to change it:** Efficiencies and limits are settings per fleet.

### C7. Dispatch order inside each hour
- **Rule:** Each hour, for each house: (1) solar serves the load directly, (2) the battery serves what is left, (3) anything still missing is unmet demand. Spare solar then charges the battery, and whatever the battery cannot take is curtailed. A house never charges and discharges in the same hour.
- **Why:** Using solar directly avoids battery losses, and a house with spare solar has no unmet demand to serve. The rule is simple, matches how a picogrid controller behaves, and makes the energy balance easy to check.
- **Affects:** Unmet demand, curtailment, battery wear and later what a house can sell.
- **How to change it:** The order lives in one method, so another policy can replace it.

### C8. Every hour is checked for energy balance
- **Rule:** In every hour, for every house, solar plus battery discharge must equal demand served plus charge plus curtailment, and demand must equal served plus unmet, within a small rounding tolerance. The run stops at the first hour that fails and names the hour and house.
- **Why:** A balance error means energy appeared or vanished, so every later number would be wrong. Catching it at the source is cheaper than finding it in a report.
- **Affects:** All runs. The check costs a few array operations per hour and can be switched off for speed once trusted.
- **How to change it:** Tolerance is `ENERGY_BALANCE_TOLERANCE_WATT_HOURS` in `defaults.py`.


### C9. The calculated clear-sky curve is a rough stand-in
- **Rule:** When no PVGIS data is saved, solar comes from a calculated clear-sky curve for the village position (the sun's height from the date, hour and position, then the Haurwitz clear-sky formula on a flat surface). Each hour uses the sun at the middle of the hour. The result is multiplied by one placeholder output fraction (0.7) to stand in for clouds, panel tilt and losses. Reports say "clear-sky (calculated, not measured)".
- **Why:** Tests and first runs need sunshine without the internet, and a curve with the right day length and seasons is better than a made-up shape. One honest knob is simpler than guessing separate cloud, tilt and loss numbers.
- **Limits:** Every day is as sunny as every other day of the same date, so there are no cloudy spells. That makes batteries look better than they will be. Use PVGIS data for real decisions.
- **Affects:** PV output for every house when no PVGIS file is saved.
- **How to change it:** Edit the output fraction and village position in `defaults.py`, or save PVGIS data.

### C10. PVGIS data becomes a typical year, saved on disk
- **Rule:** PVGIS hourly data is downloaded once for the village position (2005 to 2020, a 1 kW panel at the best fixed angle, with PVGIS's standard 14% system loss), checked, and saved under `data/cache/`. Every year is averaged into one typical year by calendar month, day and UTC hour. Output per watt of panel is PVGIS power divided by the panel size. A 29 February borrows 28 February if no downloaded year had one. A run asks for the hours it needs by date, so any year can be simulated.
- **Why:** Tests and runs must never need the internet (project rule 9), and a typical year keeps one cloudy or sunny year from deciding the result. The file is checked before it is saved so an error page cannot replace good data. PVGIS already includes losses, so the extra derating stays at 1.0 (C5).
- **Limits:** Averaging smooths out cloudy spells, so a typical year is kinder to batteries than a real bad week. PVGIS stamps values about ten minutes past the hour; each value is used for the hour that starts at that UTC hour. The tests use made-up files in PVGIS's format, because I could not download from PVGIS here. The format was checked against the PVGIS documentation, and the first real download should be looked at by eye.
- **Affects:** PV output, and the chooser: saved PVGIS data is used when present, otherwise the clear-sky curve.
- **How to change it:** Change the years, panel size, loss and tilt option in `defaults.py`, and download again.

## D. Network and trading

### D1. Trees are exact, rings and meshes are approximate
- **Rule:** Layouts shaped like trees are solved exactly. Rings and meshes use the lowest-resistance route and are labelled approximations.
- **Why:** Exact tree maths is fast. Loops need a full network solution that is too slow for large communities in version 1.
- **Affects:** Layout results.
- **How to change it:** A full solver can be added later behind the same interface.

### D1a. How a network is stored: nodes, one parent each, one cable each
- **Rule:** A network is a list of nodes. The first nodes are the houses; any later nodes are junctions (a hub or a pole). Exactly one node is the root. Every other node hangs from one parent over one cable segment. Flow over a segment is everything downstream of it, and positive flow means power moving towards the root. A ring or mesh is flattened to its lowest-resistance tree by the layout builder and carries a note saying it is an approximation.
- **Why:** A tree makes exact flow cheap: one pass up the tree from the leaves adds up each segment's flow for every hour at once, and the work grows with the number of houses. The note keeps an approximation from passing as an exact answer (D1). A junction without a house lets a star have a hub.
- **Limits:** In a flattened ring, the cables left out carry nothing, so the result is a worst case for cable loss on those houses and is kinder to the cables that are kept. Very deep chains need one pass per level.
- **Affects:** Cable current, loss and voltage drop for every layout.

### D2. You supply the layouts, the tool does not invent them
- **Rule:** The tool evaluates layouts you give it (star, chain, ring, tree, clusters with a bridge, or drawn by you). It does not choose cable routes.
- **Why:** You asked for this. Route design depends on terrain and ownership the tool cannot see.
- **Affects:** Layout comparison.

### D2a. How each layout is built
- **Rule:** Every layout starts from the house positions on the flat map and decides only which cables to lay. Star: one hub junction at the village centre, one cable from each house. Chain: houses in order along the main direction of the village. Tree: the shortest set of cables that joins every house (a minimum spanning tree). Ring: houses in angle order round the centre, then the link furthest round the ring from the root is left open. Clusters: your own labels (a street, a cohort) each get a small tree, and the cluster middles are joined by a tree of bridges. Drawn by you: the cables you list, and if they make a loop, the longest ones are left open. The root is the house nearest the village centre (the hub for a star).
- **Why:** One shared step turns links into a rooted network, so each layout is only a few lines and the work grows almost in step with the number of houses. Opening the far link of a ring keeps both arms short, which gives the lowest losses.
- **Cable length:** Straight-line distance times a route factor (placeholder 1.2, because cables do not run straight), and never less than 1 m, so a house beside a junction still has a priced cable.
- **Loops:** A cable left open in a ring or a drawn loop carries no flow in this model but is still bought, so it is in the capital cost. The network says it is an approximation (D1).
- **One cable type:** In this version every cable in a layout is the same type (the size selector changes it later). A different bridge cable is not supported yet.
- **Limits:** Distances ignore roads, property lines, rivers and the terrain. The flat map is only good over a few kilometres.
- **Affects:** Cable length, cost, losses and every layout comparison.

### D3. Cable losses are I squared times R
- **Rule:** A cable loses power equal to current squared times its resistance. The loop resistance is two times length times resistance per metre (out and back).
- **Why:** Standard DC physics. Verified by hand calculation tests.
- **Affects:** Delivered energy and voltage drop.

### D3a. The cable list is a placeholder table, and cables run warm
- **Rule:** The default catalogue has copper (1.5 to 25 mm2) and aluminium (16 to 50 mm2) cables. Resistance comes from the material's resistivity at 20 C (standard values) divided by the cross-section, then raised by a warm factor of 1.1. Each cable has a safe current and a price per metre. A segment is over its limit when the current is above the safe current. Every segment has one cable.
- **Why:** The resistivities are standard. The warm factor stands for cables in the sun, because copper resistance rises about 0.4% per degree. The safe currents and prices are invented placeholders, because no supplier prices or installation method have been chosen. The numbers are marked PLACEHOLDER in `defaults.py`, and the whole table can be replaced.
- **Limits:** Safe current depends on how and where the cable is laid (buried, in conduit, in air). One table cannot cover all of that, so the default is a rough middle value. The loop resistance counts both conductors (D3).
- **Affects:** Cable loss, voltage drop, whether a layout is allowed, and the cable cost in the total.
- **How to change it:** Edit `CABLE_TABLE` and the warm factor in `defaults.py`.

### D8. Each house's converter has a flat efficiency, a power rating and a standby draw
- **Rule:** Power going into a converter is capped at its rating. What comes out is the accepted power times a fixed efficiency (placeholder 90%). A connected converter also draws a small standby power (placeholder 0.5 W), which the network will take from the house's own energy. A trade between two houses passes two converters (sender and receiver), so 90% each delivers 81%. Direction of flow is the network's job, so the converter only sees sizes.
- **Why:** The brief asks for converter limits and losses. A flat efficiency is the simplest honest model, and the placeholders are invented until a converter is chosen. Counting both ends is physically what happens on a DC link between two 12 V houses.
- **Limits:** Real converters are less efficient at light load and have a no-load loss, so a flat efficiency is kind to small trades. The rating limits input power (not output) to keep the model simple. Cable loss is separate (D3).
- **Affects:** Energy delivered, how much a house can send or receive in one hour, and every trade's price (D4: losses are not charged to the buyer).
- **How to change it:** Change the three numbers in `defaults.py`. Each house can have its own numbers. A load-dependent efficiency would be a new class with the same methods.

### D9. A network must obey circuit laws and stay inside engineering limits
- **Rule:** For every hour, the tool solves the network's voltages and currents (the root holds the bus voltage, every house is a constant-power load or source) and then checks: (1) every cable's current against its safe current; (2) every node's voltage against a band around the bus voltage, above and below (placeholder 5%); (3) every house's power against its converter's rating; (4) the bus voltage against the top of extra-low voltage (placeholder 50 V); (5) that the cables can deliver the power at all (if not, the voltage collapses and the hour is reported, not hidden). A network that breaks any rule is reported as not feasible, in plain English with the worst case named.
- **Why:** You asked that the network be feasible from an electrical engineering point of view. The solver is tested against Kirchhoff's current law at every node, Ohm's law on every cable, and energy conservation (power in equals power out plus I squared R), so the numbers obey the physics rather than being trusted.
- **Laws and standards:** The checker cannot decide legal questions. It always shows reminders: the limits are placeholders to confirm against SANS 10142-1 (the South African wiring code, which in its 2017 edition added extra-low voltage and DC installations); IEC TS 61200-101 covers off-grid DC installations up to 60 V but leaves out installations shared between several users, which a village network is; cable current limits depend on how the cable is laid; and paid electricity trading between households may need registration or a licence under South African electricity law. None of this is legal advice. Get a qualified electrical engineer and a lawyer before real trading or building starts.
- **Limits:** The flow solver handles tree networks only (D1). Short-circuit current, fuses and earthing, cable temperature over time, lightning, and the fault behaviour of the converters are not modelled. Cable current limits are a single number per cable, ignoring the laying method. Distances ignore roads, boundaries and servitudes (D2a).
- **Affects:** Whether a layout, cable size or bus voltage is allowed at all, before cost is compared.

### D4. Buyers pay for the energy sent on their behalf, so they pay for transmission
- **Rule:** Sellers earn for the energy they send. A buyer pays for all the energy the sellers sent to serve it, including what was lost in the cables and in the seller's converter, plus a network fee on the energy it receives. Losses are therefore paid by the buyer who caused them, and nobody else.
- **Why:** The first version let the network pay for losses, but a network with no income and no outside grid cannot pay for anything. If buyers are charged for transmission, the cable size, voltage and layout change the cost, which is what the study is about, and nearby sellers become cheaper to buy from. This replaces the earlier brief wording "buyers pay for delivered energy".
- **Affects:** Settlement, who gains from trading, and which layouts look worth building.

### D4a. How one hour of money works
- **Rule:** A seller earns for the energy it sent, at the solar price for solar energy and the non-solar price for battery energy. A buyer pays the solar price for the solar energy sent on its behalf and the non-solar price for the battery energy sent on its behalf, plus the network fee on what it received. When several buyers are served by the same sellers, what the sellers sent is shared among the buyers in proportion to what each asked for, losses included, so the buyers' charges add up exactly to the sellers' earnings. The network keeps only the fee. Wallets are prepaid, so a house cannot spend more than it holds.
- **Why:** This follows D4. Hand check: a lossless 30 Wh solar trade at R2/kWh with a R0.5/kWh fee gives a seller credit of R0.06, a fee of R0.015 and a buyer debit of R0.075. If 33 Wh must be sent for 30 Wh to arrive, the seller earns R0.066 and the buyer pays 33 x R0.002 + R0.015 = R0.081.
- **Limits:** A per-kWh wheeling fee for using the cables, on top of the loss, is not built yet. It would default to zero. A real mini-grid often uses a flat tariff and spreads losses over everyone, which this does not do.
- **Affects:** Every money figure in the results.

### D10. How sellers and buyers are matched each hour
- **Rule:** Matching is local first. Starting from the outermost houses and working in toward the root, sellers and buyers under the same cable junction are matched with each other first. Only what is left over is passed up to the next junction, so near sellers are always used before far ones. Each cable can carry only so much: the lower of its safe current and the current at which the voltage at the end of the deepest path below it would sag more than the allowed band, less a small margin (2%, a placeholder). Anything beyond a cable's room stays where it is, so only trades through the limiting cable are cut. Solar energy is matched first (price tier 1); battery energy is then matched with what is still wanted, using the cable room the solar trades left (tier 2). Buyers ask for a little more than they need to cover the loss on the way, and the loss depends on how much is traded, so the matcher repeats until the figures stop changing. A seller's offer is held to its converter's rating, and a buyer's receipt to the converter's rating times its efficiency. A house never sells and buys in the same hour.
- **Why:** Nearby houses should be favoured because buyers pay for transmission (D4). One pass up the tree per tier takes time proportional to the number of houses, so it scales to tens of thousands of houses. A buyer's cost is the loss on the path its energy took, and the buyers' loss charges add up exactly to the real cable loss. Tests: hand cases (including one far seller with plenty versus two near sellers), exact energy balance, and random trees checked against the full flow solver (D9).
- **Limits:** Tiers are ordered by price (solar before battery), not by the cost of each pair, so a far solar seller is used before a near battery seller unless the loss exceeds the price gap, which is rare. Inside one junction, sellers' energy is pooled and buyers pay the pool's average loss. Loss is first order: the same flow is used on every cable on the path, so a loss over about 10% is slightly overstated. The voltage band is checked per cable from the deepest path, which is cautious; the full solver (D9) is still the final check.
- **How to change it:** Another matching rule can replace the matcher class without changing the rest.
- **Affects:** How much energy is traded, the losses and who pays them.

### D11. The order of one networked hour
- **Rule:** In each hour: (1) the standalone twin of every house is stepped; (2) each house serves its own load from its own sun, then its own battery; (3) a house that still has unmet demand wants to buy, and a house with spare sun or spare battery energy (as the selling policy allows, D6) offers it, solar first; (4) the matcher trades (D10) and the money is settled (D4a); (5) energy sold from batteries leaves them, unsold spare sun charges the battery, and anything the battery cannot take is wasted (curtailed). A house that is short never sells in the same hour.
- **Why:** A house should use its own energy before asking its neighbours, and unsold sun should not be wasted if the battery has room. Every hour is checked for energy balance for every house, with energy sold and bought counted.
- **Wallets:** A buyer cannot be charged more than its prepaid wallet holds. If a request would cost more, it is shrunk in proportion, up to 5 times (a placeholder), and if it still does not fit the buyer buys nothing that hour.
- **Limits:** Houses decide only for the current hour, with no forecasting. Sellers do not choose their price. Harm (D7) is judged per house on money and on service; a net bill is only harm if service has not improved.
- **Affects:** Everything the study reports.

### D5. Tariffs are editable
- **Rule:** Solar and non-solar prices are set in R/kWh. Defaults are PLACEHOLDER.
- **Why:** No agreed tariff exists yet.

### D6. A seller is never worse off in battery terms
- **Rule:** A seller's battery may not fall below the level it would have held with no network. This is checked by running the same houses alone in step with the real run.
- **Why:** Otherwise a house could sell its evening supply and lose power later. The shadow run makes the check cheap for any number of houses.
- **Affects:** How much a house may sell. It lowers the saving from trading, which is reported.
- **How it works:** Each hour the shadow run (the same house with no network) is stepped first. The house then serves its own load. Spare solar is first used to catch the real battery up to the shadow battery; only what is left is for sale. If the real battery is above the shadow level, the extra stored energy (after discharge losses, within the discharge power limit) is for sale too. The battery never goes below its minimum charge. This is tested on 40 random houses over 48 hours: no battery ever ends an hour below its shadow.
- **Plain-English picture:** Every house has a twin with the same panels, battery and demand that never joins the network. The twin's battery level is what the real house would have had alone. The real house may only sell in ways that keep its battery at or above its twin's.
- **Worked example (battery charge in Wh):**

| Hour | Twin's battery | Real battery before selling | What the real house may sell |
|---|---|---|---|
| 10 am | 60 | 60 | Spare solar only; the battery must still end the hour at 60 or more |
| 11 am | 75 | 70 | Spare solar first tops the battery up by 5 Wh; only solar beyond that is for sale |
| 12 pm | 80 | 95 | The 15 Wh above the twin's level, plus any spare solar |

- **Edge cases:** The battery is never sold below its minimum charge, even if the twin is lower. Power the battery has already given to the house this hour counts against its discharge power limit. With no spare sun and a battery behind its twin, nothing is sold.
- **Realism:** This is a protective design rule, not a model of how households behave. Real households choose to sell by price and habit, and a real controller would have to estimate the twin's level. See the open question below.
- **Other policies:** Surplus only sells spare solar and never touches the battery. Unrestricted sells spare solar and drains the battery to its minimum. Unrestricted shows what trading could do with no protection, and the same test proves it does leave houses worse off.
- **Limits:** The guarantee protects stored energy, not money. A house can still pay more than it would alone, which is checked separately by D7.
- **How to change it:** Switch the policy to a surplus-only or unrestricted one.

### D7. No house worse off than standalone (on by default)
- **Rule:** The answer shows whether every house pays no more than it would alone, and the cost of enforcing that.
- **Why:** You approved it. A scheme that harms some households will not be accepted.
- **How it is measured:** Two separate checks, with no rand price on unserved energy. (1) Money: what a house pays for bought energy and fees, minus what it earns (its net bill). A house standing alone pays nothing, so a net bill above zero is flagged only if the house's service has not improved, that is, its unmet demand is not lower than its standalone twin's (you decided this on 17 December). (2) Service: unmet demand compared with the standalone twin; any increase is flagged. A house is no worse off only if neither check flags it. A single rand-based number can be added later if a defensible price for unserved energy is agreed.
- **How to change it:** A setting. The result always shows its cost.

### D12. The ideal controller benchmark
- **Rule:** For a small cluster (at most 50 houses, a placeholder), a linear programme with perfect foresight of sun and demand works out the least unmet demand the cluster could reach. Houses share freely through the network, with every transfer passing through two converters (efficiency squared, from the mean converter efficiency), within each converter's rating. The batteries follow the same rules as the simulator. By default no house may end with more unmet demand than it would have alone. The gap compares standalone, our selling rules and this ideal: the share of the ideal saving that the rules achieve.
- **Why:** You asked how far simple rules are from the best possible. It also shows what a protective rule costs.
- **First measurement (two-house test village):** selling everything reaches about 97% of the ideal saving, selling only spare sun about 61%, and the seller guarantee about 55%. The guarantee costs saving because a seller tops up its own battery before it sells.
- **Limits:** The ideal ignores cable limits, voltage drop and cable loss, wallets, tariffs and the one-hour decision limit, so it is an upper bound, not a layout result. It is only for small clusters. A real controller cannot see the future.
- **Affects:** Nothing in the study itself. It is a yardstick to judge the selling rules.

### D13. Linked sizing treats the village as one pool (T24)
- **Rule:** The cohort-level sizing programme (`CommunitySizingOptimiser`) lets every cohort send energy into one village pool and take energy out. In each hour the energy received by all houses is at most the energy sent times the pool efficiency, and the energy sent is at most the pool transfer limit. Each house also keeps its own converter rating on what it sends. Every cohort must meet the unmet-demand target on its own. The programme chooses only the panel and battery of each cohort; cable cost is added afterwards (T26) and the cable choice is T25.
- **Why:** You chose this on 17 December: cohorts are mixed through the village, so there is no cohort-to-cohort cable map, and the programme stays small for any village size.
- **How the pool is estimated from the layout (you can edit both numbers afterwards):** Efficiency = the mean converter efficiency squared (a transfer passes two converters) times one minus the average path loss. The average path loss assumes a typical trade (placeholder 10 Wh per hour) between two houses and uses the mean loop resistance over all pairs of houses in the layout. The transfer limit is the sum of the room on the cables that leave the root, since all pooled energy has to cross the village centre.
- **Limits:** It ignores where each cohort lives. The typical trade size is an assumption, and the loss is first order. The root-cable room is generous for local trades that never reach the root. It counts equipment only, so a saving here is the most the cables may cost, not a final answer. The full hour-by-hour study (T20) still checks any chosen design.
- **Affects:** E2, T26 (layout comparison).

### D16. A study run starts from the cohort mean house (T27b)
- **Rule:** Before sizing, each cohort that has at least one house is reduced to one typical house: the mean demand and the mean sun of its houses, hour by hour, with the number of houses it stands for (your choice of 17 December). A cohort that rounded to no houses is left out and the screen is warned. Demand and sun are read a week of days at a time, so a large village never holds a whole year in memory.
- **Why:** The sizing programme (D13) needs one typical house per cohort, and a big village must scale to 100,000 houses.
- **Limits:** The mean house hides heavy and light users inside a cohort. The hour-by-hour check on the sized village (T27d) shows how many houses still meet the target. Today every house sees the same sun.
- **Affects:** E2, D13.

### D17. The best layout is checked hour by hour with the sized equipment (T27d)
- **Rule:** After the layouts are ranked, the best one is laid with its chosen cable (D14), every house of each cohort is given that cohort's linked panel and battery (D13), and the full study (D6, D10) runs for every hour: trading, wallets and settlement. The seller guarantee is used when "no house worse off" is on (the default, D7); if it is turned off, sellers may drain their batteries. The result reports, for every house and every cohort, the unmet share of demand against the allowed share, the no-house-worse-off checks, the energy sold, the cable loss and the energy balance error (which must be zero).
- **Why:** The sizing and ranking are screening models of cohort-mean houses and a pooled network. This check shows whether the real village, with its spread of houses, actually meets the target and harms nobody.
- **Limits:** Only the best layout is simulated. Houses with heavy demand inside a cohort can miss the target even when the cohort as a whole meets it; the result says how many houses meet it. Wallets all start with the same balance (placeholder). The setting "start at the first solar hour" is not applied yet.
- **Affects:** D6, D7, D10, D13, D14, the answer page.

### D18. One study runs in a fixed order and returns a plain summary (T27e)
- **Rule:** A study runs in this order: (1) read the cohort mean houses (D16); (2) build every layout you asked for (star, chain, ring, tree, cluster or drawn) from the house locations; (3) size and rank them, with the cable chosen for each (D13, D14, D15); (4) lay the best one with its chosen cable and run the full hour-by-hour check on a village given the linked sizes (D17); (5) write the summary. The summary holds only plain numbers, words and lists: the community, the costs against standing alone, every layout with its cost or why it cannot be built, the sizes of one house of each cohort, the results of the check, a one-sentence headline and a list of warnings. The headline says whether linking pays and by how much. Warnings name layouts that cannot be built, cohorts with no houses, an approximate layout, cohorts and houses that miss the target, and houses worse off than alone.
- **Why:** The web page, the run history and the Excel report all read the same summary, so they cannot disagree.
- **Limits:** Only layouts you ask for are compared (D2). The summary does not hold hourly detail: the Excel report re-runs from the saved settings and seed (G1). Which hours of the run are recorded for Excel is a sample of houses (100 by default, `HOURLY_SAMPLE_HOUSES`). In the small test village the identical cohorts gain nothing from linking, and the answer says so.
- **Affects:** G1, G3, T28 (API), T29 (Excel).

### D14. The cable is the cheapest single cable that passes every check (T25)
- **Rule:** Given a layout and the hours that matter (for example the worst sunny hour and the worst evening hour), the selector lays one cable type everywhere and runs the full feasibility check (D9) on it. It tries the catalogue from the cheapest price per metre upwards and stops at the first cable that passes. The checks are the safe current of every cable, the voltage band, the converter rating, the extra-low-voltage ceiling and a new limit on cable loss: the loss may not exceed a share of the energy fed into the network (10% is a placeholder, `MAX_LOSS_FRACTION`). If nothing passes, the answer says so and gives the reasons the cheapest cable failed.
- **Why:** Cost of one cable is length times price, so the cheapest-first order is exact for one cable everywhere. It also tells the engineer why a cheaper cable lost.
- **Limits:** One cable everywhere, not a thick trunk with thin branches (a later improvement could size each segment). Only the hours given are tested, so the choice is only as good as those hours. The loss limit is a limit, not a price: the value of the lost energy is not traded off against cable cost. The bus voltage is fixed per run; compare voltages by running the selector once per voltage. Prices are placeholders.
- **How to change it:** The catalogue, the loss limit, the voltage band and the bus voltage are all settings.
- **Affects:** T26 (layouts are ranked by annualised cost including the chosen cable).

### D15. Layouts are ranked by yearly cost: equipment plus cable (T26)
- **Rule:** For each layout you supply, the comparer (1) estimates the village pool from the layout (D13), (2) sizes the panels and batteries of every cohort with linking (D13), (3) finds the cheapest cable that passes every check (D14) for the hours you give, and (4) adds the yearly equipment cost to the yearly cable cost. The ranking lists the buildable layouts cheapest first, beside the cost of every cohort standing alone. Linking pays when the best layout costs less each year than standing alone. A layout that no cable can serve is listed apart, with the reasons.
- **Why:** This is the central question of the project: is linking cheaper than upgrading each house, and which layout is best?
- **Cable cost:** The cable purchase price (length times price per metre, spare cables included) is spread over its lifetime with the same discount rate as the equipment (25 years is a placeholder, `CABLE_LIFETIME_YEARS`). Trenching, poles, labour, converters at the houses and maintenance are not costed yet.
- **Which hours test the cables (T27c):** The cable check uses two hours of the whole run: the hour when the village has the most surplus (panels you specified minus demand, summed over every house) and the hour with the most deficit. Each house's power in those hours is held to its converter rating. These are real hours of the run, not an invented worst case, so a rare hour with an unusual mix is not tested. The panels used are the ones in the cohort settings, not the newly sized ones, because the sizes depend on the layout's efficiency (not on its cable).
- **Cable loss:** It is not given a price of its own. Loss enters the pool efficiency (D13), which makes linked panels larger, and it is also limited by D14.
- **Limits:** The comparer only evaluates layouts you supply (D2); it does not invent or improve a layout. All layouts are checked with the same hours of house power, so those hours should include the worst sunny and the worst evening hour. Equipment and cable costs are placeholders. The result is a screening answer: the best layout should then be run through the full hour-by-hour study (T20).
- **Affects:** E1, the answer page and the Excel report (later tasks).

### D19. The web API starts studies as background jobs and keeps run history (T28)
- **Rule:** The web page talks to the engine only through the API. `POST /studies` checks the request, returns at once with a job id (HTTP 202) and runs the study in one background worker thread inside the server. The page asks `GET /jobs/{id}` until the job is done or failed; a finished job gives the id of the saved run. Saved runs are listed, opened, renamed and deleted with `GET /projects/{project}/runs`, `GET /runs/{id}`, `PATCH /runs/{id}` and `DELETE /runs/{id}`. `GET /health` says the server is up and which software version it runs.
- **Why:** A study can take minutes, so the page must not wait on one web request. One worker keeps the laptop usable and the results in a clear order. The engine stays free of web code (a test checks its imports), so it can be run from a script or a notebook.
- **Answers to mistakes:** A request that does not make sense (for example the settings say 4 houses but 3 are given) is refused with 422 and a plain sentence, and no job is made. An unknown job or run is 404 with a plain sentence. A study that fails shows the reason in its job.
- **Web addresses:** Only the addresses in `ALLOWED_ORIGINS` (the local page, port 5173, for now) may call the API from a browser. Change it when the page is deployed.
- **History file:** The run history is one SQLite file (`HISTORY_DATABASE_PATH`, or the environment variable `NOMZAMO_HISTORY_DB` on a server with a persistent disk). It is ignored by Git, so no community data is committed (POPIA).
- **Limits:** Jobs live in memory, so a server restart loses unfinished jobs (finished runs are saved). Progress is three coarse messages. There is no sign-in, so anyone who can reach the server can read the history; add sign-in before a public deployment. One server process only.
- **Affects:** G3, F1 (the Excel report is made from a saved run) and the web page tasks.

### D20. The Excel report repeats the saved run (T29)
- **Rule:** The report is built from a saved run by repeating the study from its saved settings and seed, then writing the workbook. Building runs as a background job (`POST /runs/{id}/report`); when the job is done the file is downloaded with `GET /runs/{id}/report.xlsx`. Sheets: Inputs (software version, date, house count, settings, layouts and costs), Summary (headline, warnings, every number), Village hourly (every house added up), and one hourly sheet per sampled house ("House 5 hourly"; house numbers start at 1, in the order of the houses list).
- **Hourly columns (F1):** Date and hour, hour of day, demand, PV generation, net (generation minus demand: positive is an excess, negative is a deficit), energy stored in the battery at the end of the hour, charged, discharged, unmet demand and curtailed PV. All in kWh. The net is worked out from the two columns beside it, so it matches in every row.
- **Why repeat the run:** The saved record holds the summary only, not every hour of every house, which would make the history database huge. The study is repeatable from its settings and seed, so the hours come back the same.
- **Software version:** The Inputs sheet shows the version that saved the run. If the software has changed since, the repeated hours can differ from the first run; check the version before trusting an old run's hourly sheets.
- **Privacy:** The houses' places (latitude, longitude) are not written to the Inputs sheet, only the house count (POPIA).
- **Limits:** Values are written as numbers, not live formulas, because the hours come from a simulation that Excel cannot repeat. Only the sampled houses (default 100) get their own sheet; the village sheet still covers every house. The zipped CSV of every house is a separate download (D23). Report files are kept in `data/reports/` (ignored by Git) and are not deleted when a run is deleted.
- **Affects:** F1, G3.

## E. Optimiser and results

### E1. Objective is total annualised cost in rand
- **Rule:** Equipment cost is spread over its lifetime using a discount rate, and cable cost is added. The tool minimises the total while meeting the service target.
- **Why:** One number engineers can compare between "upgrade each house" and "link houses".
- **How to change it:** Lifetimes and the discount rate are editable.

### E2. Sizing uses one representative house per cohort
- **Rule:** The linear programme sizes one typical house per cohort and applies the answer to the whole cohort.
- **Why:** Keeps the problem small for any village size. Results are then checked with the full simulation.
- **How sizing works (T23, your answers of 17 December):** The panel and the battery can be any size (continuous), then rounded to real products later. The service target is a share of demand that may go unserved over the run (5% is the placeholder). The battery follows the simulator's rules (efficiencies, minimum and maximum charge, power limits), and it must end the run at least as full as it started, so it cannot be emptied for free. Costs (R per watt of panel, R per Wh of battery, lifetimes, discount rate) are placeholders you can edit, spread over their lifetimes with a capital recovery factor. The sizes found are checked by simulating them hour by hour.
- **Cohort or house (your choice, 17 December):** Sizing has a switch. In cohort mode every house of a cohort gets one size, worked out for a typical house (the average demand and sun of the cohort). In house mode every house is sized on its own. Cohort mode is fast; house mode is accurate for houses that differ. Either way the sized equipment is simulated hour by hour, and the result says how many houses meet the target. In the test village, cohort sizing left the heavy user short while house sizing met the target for everyone. House mode costs more equipment in total when houses differ.
- **Speed:** Each house takes about 0.3 s for six weeks of hours but about 7.6 s for a full year, so house mode over a full year for 400 houses would take about 50 minutes on one core. Size on a few representative weeks instead, then check the full year by simulation.
- **Limits:** The battery power limits are fixed numbers, not tied to the battery size. Only one representative house per cohort is sized, so a cohort's own spread of demand is not reflected. The share of unmet demand is over the whole run, not per day, so a long bad spell can be hidden by good weeks.

### E3. Every run is reproducible
- **Rule:** The Excel workbook has an Inputs sheet with all settings, the seed, the software version and the date.
- **Why:** So anyone can see what produced a result and run it again.

### E4. Privacy
- **Rule:** House locations are personal data (POPIA). They are never committed to Git and are kept out of public files.
- **Why:** The repository is public for now.

## F. Reporting, layouts and extra optimiser (decided after review)

### F1. Summary on screen, detail in Excel
- **Rule:** The web page shows summaries and charts for a sample of houses. The Excel download has the detail: Inputs, summary, per-house and per-cohort sheets, and hourly rows for a chosen sample of houses (default 100). Full hourly data for every house is a separate zipped CSV download.
- **Why:** Excel stops at 1,048,576 rows per sheet, which is about 119 houses for a year of hours. A browser also cannot draw 100,000 houses. The zipped CSV keeps all detail without that limit.
- **Hourly columns (asked for by a teammate, 17 December):** Every hourly sheet has, for each hour, the demand, the PV generation, the energy stored in the battery (and the charge and discharge), and the net, which is generation minus demand: a positive net is an excess and a negative net is a deficit. The unmet demand and the curtailed energy are shown beside it, because they are what is left after the battery has done its work. There is one hourly sheet for each sampled house, and one more for the whole village with every house added up, so the village totals do not depend on the sample. All in kWh and kW at the edge, as in A1.
- **Affects:** Results page and the report writer.
- **How to change it:** The sample size is a setting.

### F2. "Clusters with a bridge" is an approximation of the paper
- **Rule:** The layout in Fig. 21(a) of the paper is built as small groups of houses joined through one bridging node. Group size and bridge position are settings.
- **Why:** The paper does not give enough detail to copy it exactly. This is labelled as an approximation in the tool.
- **How to change it:** Replace the layout settings or draw your own.

### F3. The cohort-level network optimiser is included, after the core engine
- **Rule:** `CommunitySizingOptimiser` (T24) is built after the simulation works. It treats each cohort as a node and tests whether building extra solar and battery for trading is cheaper than upgrading each house alone. Its answer is always checked by the full simulation.
- **Why:** It answers the research question directly, and cohorts keep it small for any village size. It is an approximation, so it must not be trusted without the check.
- **How to change it:** It is a separate class and can be left out.

## G. Run history

### G1. Past runs are saved automatically
- **Rule:** Each run is stored with its project, name, date, all settings, the seed and the software version, plus the headline results and a sample of hourly detail. Full hourly data is regenerated from the settings and seed when asked for.
- **Why:** Engineers need to find, compare and repeat earlier runs. Storing every hour of every house for every run would grow without limit. The same settings, seed and version give the same answer, so regeneration loses nothing.
- **Affects:** Storage and the Past runs page.
- **How to change it:** Retention and the sample size are settings. A run can be deleted by hand.

### G3. What a saved run holds, and how it is stored (T27)
- **Rule:** A saved run is a project name, a run name, the date (UTC), the software version, the settings and the summary. Settings and summary are stored as JSON text, so they hold only plain numbers, text, lists and dictionaries (no NaN, no numpy numbers); anything else is refused with a message instead of being stored broken. The repository gives each run a random id and its date, so two runs never share an id. Runs are listed per project, newest first. A run can be renamed or deleted on its own, and neither touches any other run. Asking for an id that does not exist is an error, not an empty answer.
- **Why:** JSON text means the table does not change when settings are added. Generating the id and date in one place keeps them trustworthy.
- **Limits:** One project name is just text until the projects task (T36). The list returns whole records, which is fine while summaries stay small (hourly detail lives in the Excel file, F1). There is no search, paging or retention limit yet.
- **Affects:** G1, G2, the API (T28) and the Past runs page (T38).

### G2. History needs storage that survives restarts
- **Rule:** History is only as durable as the database behind it. On Render's free tier the disk is wiped on restart or redeploy, so history would be lost there.
- **Why:** This is a limit of free hosting, not of the design. The repository class is swappable, so a persistent database can be chosen without changing the engine.
- **Affects:** Deployment (T37). The choice of a persistent database is an open decision.
- **Decision:** Until a paid Render plan with a persistent disk is chosen, the tool runs on your laptop and the SQLite history file stays there. The file uses a `.db` name so Git ignores it (it can hold house locations, which are personal data under POPIA). Back it up by copying the file.
- **How to change it:** Move to a paid host with a persistent disk, or a hosted database, by swapping the storage class.

## H. Settings and input checking

### H1. Settings are checked once, in plain English, and then frozen
- **Rule:** Every setting is validated when it is created. A bad value is refused with a plain sentence that names the setting (for example "House count must be at least 1." or "Cohort shares add up to 90%, but they must add up to 100%."). Misspelt or unknown settings are reported instead of ignored. Once created, settings cannot be changed.
- **Why:** The settings screen shows these messages to engineers, so they must make sense without knowing the code. A typo that is silently ignored would give a plausible but wrong answer. Frozen settings mean a run cannot change halfway, so a saved run (G1) really records what was used.
- **Affects:** Every study and the web form.
- **How to change it:** Limits live next to each setting. Rounding allowed on cohort shares is `COHORT_SHARE_TOLERANCE_PERCENT` in `defaults.py`.

### H2. Cohort shares must add up to the whole village
- **Rule:** The shares of all cohorts must total 100% (within 0.01% for rounding), and each cohort needs its own name. A cohort may have no battery or no panel.
- **Why:** A total below or above 100% would leave houses unaccounted for or invented. Names identify cohorts in reports.
- **Affects:** Population building (T08).

### H3. Settings are built in stages
- **Rule:** The tool settings (StudySettings, CohortSpecification, TariffSettings) exist now. Cost settings come with the cost model (T26) and the final summary of results with the metrics (T19).
- **Why:** A setting is only useful once something uses it, and cost settings depend on choices not made yet.

## I. Web page

### I1. A step-by-step page, a light look and OpenStreetMap (T30)
- **Rule:** The page is a wizard with six steps in order: Community, Households, Network, Prices, Run, Answer. The look is clean and light. The map background comes from OpenStreetMap tiles.
- **Why:** You chose these on 17 December. A wizard is the easiest route for engineers who are new to the tool, and OpenStreetMap is free and needs no key at this traffic.
- **Talking to the backend:** Only `ApiClient` calls the API. Components never call `fetch`. The API address is `API_URL_DEFAULT` in `frontend/src/defaults.ts`, changed with `VITE_API_URL`.
- **Limits:** Map tiles are an outside request, so the map background needs internet (the houses and cables are still drawn without it). The page has no sign-in (see D19).
- **Affects:** T31 to T38.

### I2. Household kinds are percentages that always add up to 100 (T31)
- **Rule:** On the Households step each kind of household has a share slider. Moving one slider rescales the other kinds in proportion, so the total stays exactly 100%. If the others were all at zero they share what is left equally. Adding or removing a kind splits the village equally again. A lone kind is always 100%. Rounding to two decimals is fixed by the last other kind, so the total is never 99.99 or 100.01.
- **Why:** You asked for cohorts as percentages. The backend refuses shares that do not add up (B-rules), so the page never lets the total drift.
- **Two diversity sliders:** "Daily routine diversity" and "Load size diversity", each from 0 to 1 in steps of 0.05, with words beside the value (from "Identical" to "Very different") and a plain sentence at each end. They start in the middle, as the Python defaults do.
- **Checks on the page:** The page lists problems in plain sentences (a blank name, no households, no days, a repeated or blank kind name, shares not adding to 100). The API checks everything again, so the page is a help and not the only guard.
- **Not built yet:** When community demand is uploaded it replaces the sliders (B2); the page will show the sliders as unused then. The upload step comes with the network and data tasks.
- **Starting numbers:** Names, panel size, battery size, fridge and TV shares are placeholders in `frontend/src/defaults.ts`.
- **Affects:** B2, B9, B10, T32 onwards.

### I3. House places and layouts on the Network step (T32)
- **Rule:** House places come from an uploaded or pasted list (a header row with label, latitude, longitude and, if known, cohort; commas, tabs or semicolons) or from a sample village on a square grid (30 m apart, near Ermelo) so the tool can be tried without real data. Reading a list changes the household count to match. A list with any problem is refused as a whole, with a sentence per problem that counts rows as a person does (the header is row 1).
- **Layouts:** Tick star, chain, ring, tree or cluster to compare them; each is built on the server from the house places. You can also draw your own layout by joining pairs of houses; cables between the same two houses, a house to itself, or houses that do not exist are refused. The engine only evaluates the layouts you give it (D2).
- **Before a run:** The page lists what is missing in plain sentences: no places, a different number of places and households, a house whose kind is not one of the kinds of household, no layout, a cluster layout when not every house has a kind, a drawn layout with no cables, or two layouts with the same name.
- **Map:** OpenStreetMap tiles, a dot per house and a line per cable of a drawn layout. Star, chain, ring, tree and cluster layouts are not drawn on the map, because they are built on the server and the page does not repeat that work. The first real look at the map in a browser still has to be done by a person.
- **Privacy:** House places stay in the browser until a study is started. They are not saved in the run history (only the settings and the summary are) and the Excel Inputs sheet leaves them out (D20, POPIA).
- **Contract:** `backend/tests/fixtures/frontend_request.json` is the request the page builds for a small village. The page test checks the page builds exactly this, and a backend test checks the API accepts it, so the two cannot drift apart unnoticed.
- **Affects:** B (house places), D2, T34 (the Run step shows the checks).

### I4. The Prices step: every number has a unit and a note, and is checked (T33)
- **Rule:** The Prices step holds the three tariffs (solar, battery energy and network fee, in R/kWh), the equipment costs (panel R per W, battery R per Wh, the three lifetimes in years, the discount rate in percent a year), the service target (allowed unserved demand, in percent of demand) and the "no house worse off" switch (D7, on by default). All money is in rand. Each number shows its unit and a note that it is a placeholder until a real quote or agreed tariff replaces it.
- **Checks:** Prices, costs, the discount rate and the target cannot be negative; the target cannot be above 100%; a lifetime must be more than zero (a lifetime of zero would divide by zero when the cost is spread over the years). The problems are shown in plain sentences at the bottom of every step and again before a run.
- **Percent on the page, fractions in the engine:** The page shows the discount rate and the target as percentages and sends fractions (5% becomes 0.05, rounded to six places so it is exact).
- **Starting values:** The page has its own copy of the starting numbers (`frontend/src/defaults.ts`). A backend test reads the request the page builds and checks the starting costs, tariffs and target equal the backend defaults, so the two copies cannot drift apart unnoticed.
- **Not editable yet:** The cable table (sizes, materials and prices per metre) comes from the backend's built-in table; the page says so. Editing it needs a backend change and is a later task.
- **Affects:** E1, D7, T34.

### I5. Running a study from the page (T34)
- **Rule:** The Run step lists what is still missing in plain sentences and keeps "Start the study" switched off until nothing is missing, the run has a name, and no study is already running from this page. A started study is followed by asking the API how its job is going every 1.5 seconds (`JOB_POLL_MILLISECONDS`); the job's latest message is shown. When it is done a button leads to the Answer step. When it fails, the reason is shown in words; a request the API refuses (such as a 422) shows the API's own sentence.
- **Project name:** For now the community name is the project the run is saved under. Separate projects for separate communities come in T36.
- **Limits:** A study can be stopped with the Stop button (D21). Leaving the page stops the page asking, but the server keeps working on the job and still saves the run, which then appears in the history. Progress is three coarse messages (D19). The page keeps the job id only in memory, so reloading the page loses the link to a running job; the finished run is still in the history.
- **Address of the API:** `VITE_API_URL` when the page is built, otherwise `API_URL_DEFAULT` in `frontend/src/defaults.ts`.
- **Affects:** D19, T35, T36, T38.

### D21. A study can be stopped; it stops at safe points and saves nothing (T34b)
- **Rule:** The Run step has a "Stop the study" button while a study runs. It calls `POST /jobs/{id}/cancel`. The study does not stop in the middle of a calculation; it checks a stop flag (a `CancelToken`) at safe points: before it starts, before each layout is sized, before each chunk of days in the hour-by-hour check, between its stages and just before saving. When it sees the flag it stops, the job ends as "cancelled", and **nothing is saved** to the run history. A job still waiting its turn is cancelled without ever starting. A report being built is stopped the same way and writes no file.
- **Why:** You asked for a cancel button. Killing a thread from outside is unsafe in Python and could leave a half-written run. Stopping at safe points is clean and keeps the engine free of web code (the token is plain Python).
- **Delay:** Stopping can take a few seconds, because the study must reach its next safe point. The page shows "Stopping the study." until the job says it has stopped. If the study finishes before the stop is seen, it is saved as normal and the page shows the answer.
- **Rules of the states:** A finished, failed or already cancelled job cannot be cancelled again and keeps its message. Cancelling one job never touches another.
- **Limits:** Work already done by the sizing solver for a single layout cannot be interrupted, so a very slow single layout delays the stop. A server restart still loses unfinished jobs (D19).
- **Affects:** D19, I5, T29 (report jobs), T34.

### I6. The Answer page (T35)
- **Rule:** After a study finishes, the Answer step loads the saved run from the API (`GET /runs/{id}`) and shows, in order: the headline sentence, the warnings, both yearly costs (each house on its own and the best linked layout), a table of the layouts compared (with the reasons when a layout cannot be built), three charts, a table of equipment per kind of house (alone and linked), the hour-by-hour check in short sentences, and the Excel report button.
- **Charts:** Cost per year of each option, and panel size and battery size per kind of house, alone and linked. They are drawn from the saved summary, which holds no hour-by-hour series. The hour-by-hour detail stays in the Excel report, so the page stays light for 400 or 100000 houses.
- **Excel report:** The report is made when you press "Make the Excel report" (a background job, D20), and the page then shows a download link. The report is not made automatically, because it can be large.
- **Unreadable runs:** If a saved summary does not have the shape the page expects, the page says so in a sentence instead of showing wrong numbers. A backend test compares the real summary with a saved example the page tests also read, so the two cannot drift apart without a test failing.
- **Limits:** No hour-by-hour chart on the page yet. The report cannot be stopped from the page (the API can). Only the run just finished is shown; the list of past runs comes in T38.
- **Affects:** D19, D20, I5, T36, T38.

### I7. One project per community (T36)
- **Rule:** Every saved run belongs to one project, and one project is one community. Projects never see each other's runs: listing, opening, renaming and deleting always work inside one project or on one run id. The Run step has a "Project" field that starts as the community name and can be changed; the field suggests projects that already have saved runs (from `GET /projects`, which gives each project's name and number of runs) and says when a new project will be made. A project exists as soon as it has a saved run and disappears from the list when its last run is deleted.
- **Why:** Different communities have different houses, demand and layouts, so comparing runs across them would mislead. Keeping them apart also keeps the personal data of one village out of another's history (POPIA).
- **Limits:** There is no separate "create project" or "delete project" action, and no rename of a whole project; the Past runs page (T38) lists the runs of one project. No sign-in yet, so anyone who can reach the server can see every project (see the cloud task T37).
- **Affects:** D19, I5, T37, T38.

### D22. Deployment on Render, free plan first (T37)
- **Rule:** The API runs as one Render web service and the page as a Render static site, both described in `render.yaml`. The server reads where to keep its files and which web address may call it from environment variables (`NOMZAMO_HISTORY_DB`, `NOMZAMO_REPORT_DIR`, `NOMZAMO_CACHE_DIR`, `NOMZAMO_ALLOWED_ORIGINS`), and uses the defaults when they are not set. A smoke check asks a running server whether it is up, whether the page may call it and whether it can list projects.
- **Why:** You chose Render and said the history stays on the laptop until a paid plan with a persistent disk. Reading settings from the environment means moving to a paid plan is a settings change, not a code change.
- **Limits:** On the free plan the server sleeps when idle and loses its files on every restart, so history, reports and cached solar data do not last. Only one instance can run (jobs live in memory). There is no sign-in. The steps that need your Render account are in `docs/DEPLOYMENT.md`; they have not been run, so the blueprint has never been tried on Render itself.
- **Affects:** D19, I5, I7, T38.

### I8. The Past runs page (T38)
- **Rule:** The last wizard step, "Past runs", lists the saved runs of one project, newest first, with each run's name, date and headline sentence. The project starts as the community name and can be changed by typing another. A run can be opened (it then shows on the Answer step), renamed (a blank name is not allowed) or deleted. Delete asks a second time ("Yes, delete" or "Keep it") because a deleted run cannot be brought back. Only the chosen run changes; runs of other projects are never touched (I7).
- **Why:** You asked for run history saved per project, with the detail in Excel and the summary on the page. This page is how the history is read.
- **Limits:** Comparing two runs and re-running a run with changed settings (both named in the task list) are not built yet. The list is not paged or searched, so a project with thousands of runs shows them all. Deleting a run does not delete an Excel report file already made for it. No sign-in (D22).
- **Affects:** D19, I6, I7, D22.

### D23. The zip of every house's hours (T40)
- **Rule:** Beside the Excel report, a run can be exported as one zip with a CSV file of hours for every house (`house_1_hourly.csv`, `house_2_hourly.csv`, and so on, numbered from 1 in the order of the houses list) and `village_hourly.csv` with every house added up. The columns are the same as the Excel hourly sheets (kWh). It is a background job: `POST /runs/{id}/houses`, then `GET /runs/{id}/houses.zip` when the job is done. The Answer step has a button for it. If no layout could be built, the zip holds only a `README.txt` saying so.
- **How:** The study is repeated from its saved settings and seed (as in D20). Sizing is done once. The hour-by-hour check is then repeated for groups of houses (50 at a time, `CSV_HOUSES_PER_PASS`), recording only that group's hours, so memory stays flat for any number of houses. Houses are linked, so each pass simulates the whole village again; the village totals are the same in every pass.
- **Why:** You asked for full detail in a separate download, with the Excel file kept light. Recording every house at once would need hundreds of megabytes for 400 houses over a year, and far more for larger villages.
- **Limits:** The time grows with the number of passes: 400 houses is 8 passes, 100000 houses would be 2000 passes and is not practical; use the Excel sample for very large villages. The file is built under a temporary name and only given its real name when complete, so a stopped job leaves no half-written zip. Like reports, the zip is not deleted when its run is deleted.
- **Affects:** D19, D20, F1.

### I9. A pastel look on a white page (T41)
- **Rule:** The page has a white background with soft blue, pink and green. The colours are set once, as variables at the top of `frontend/src/styles.css`, and the two chart bar colours are `BAR_COLOURS` in `frontend/src/defaults.ts` (pastel blue and pink). Steps in the menu take turns at blue, pink and green; buttons are blue and turn green when hovered; warnings are pink; the headline is green. Text stays dark so it can be read.
- **Why:** You asked for a white page with light pastel colours for the presentation.
- **Limits:** Pastel bars on white are lighter than before, so a projector in bright light may wash them out. The bar colours are a placeholder you can change in one line.
- **Affects:** I1, I6.

### D24. The bus voltage is a setting of the study (T42)
- **Rule:** A study request carries `bus_voltage_volts` (more than 0; the default is 12 V, the Peco picogrid voltage). It sets the voltage of the shared cable for sizing, the cable choice and the hour-by-hour check. The Prices step has a "Network" group with a "Bus voltage" field, limited to 50 V (the top of extra-low voltage, D9). Saved runs from before this setting load with 12 V.
- **Why:** The first full test of the demo showed that at 12 V no linked layout of 40 houses, 30 m apart, can be built: the cables cannot carry the current and the voltage collapses. At 24 V one star layout with aluminium 16 mm2 passes, and at 48 V a star with copper 2.5 mm2 passes. Which voltage and which cable give the lowest cost is the question of the study, so the voltage must be something the engineer can change.
- **Limits:** One voltage for the whole network. Converter efficiency and rating are the same at every voltage (placeholders, D8); real converters differ by voltage. Cable prices are placeholders (D3a). The Answer page does not yet print the voltage; put it in the run name.
- **Affects:** D9, D13, D14, D15, D19.
