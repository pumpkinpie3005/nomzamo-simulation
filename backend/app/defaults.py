"""All default parameters in one place (rule 7). Units are in the names.

PLACEHOLDER means the number is not real data and engineers must confirm it.
SOURCE names where the number comes from. CONVENTION is a modelling choice, not a measurement.
"""

# --- time (assumptions A1 and A4) ---
TIME_STEP_HOURS = 1.0  # CONVENTION: one simulation step is one hour
TIME_ZONE_NAME = "Africa/Johannesburg"  # CONVENTION: SAST, no daylight saving
START_AT_FIRST_SOLAR_HOUR = True  # CONVENTION: avoids an arbitrary midnight start (assumption C2)

# --- numerical checks ---
ENERGY_BALANCE_TOLERANCE_WATT_HOURS = 1e-6  # CONVENTION: rounding allowed in balance checks

# --- picogrid sizes from the Aswat, Cronje and van Wyk paper ---
PICOGRID_MAX_POWER_WATTS = 500.0  # SOURCE: Aswat 2026 12 V picogrid max; PLACEHOLDER
TIER_2_BATTERY_CAPACITY_WATT_HOURS = 90.0  # SOURCE: Aswat 2026 Tier 2; PLACEHOLDER
TIER_2_GENERATION_WATT_HOURS_PER_DAY = 237.0  # SOURCE: Aswat 2026 Tier 2; PLACEHOLDER

# --- battery behaviour (assumption C3) ---
BATTERY_CHARGE_EFFICIENCY = 0.95  # PLACEHOLDER: fraction of charging energy that is stored
BATTERY_DISCHARGE_EFFICIENCY = 0.95  # PLACEHOLDER: fraction of stored energy delivered to the load
BATTERY_MIN_STATE_OF_CHARGE_FRACTION = 0.2  # PLACEHOLDER: lowest allowed charge share
BATTERY_MAX_STATE_OF_CHARGE_FRACTION = 1.0  # PLACEHOLDER: highest allowed charge share
BATTERY_MAX_CHARGE_POWER_WATTS = 50.0  # PLACEHOLDER: charge power limit
BATTERY_MAX_DISCHARGE_POWER_WATTS = 100.0  # PLACEHOLDER: discharge power limit
BATTERY_STARTING_STATE_OF_CHARGE_FRACTION = 0.5  # PLACEHOLDER: charge at the start of a run

# --- tariffs and fees (assumptions D4 and D5) ---
SOLAR_TARIFF_RAND_PER_KILOWATT_HOUR = 2.0  # PLACEHOLDER: solar energy price
NON_SOLAR_TARIFF_RAND_PER_KILOWATT_HOUR = 3.0  # PLACEHOLDER: price of battery-sourced energy
NETWORK_FEE_RAND_PER_KILOWATT_HOUR = 0.5  # PLACEHOLDER: fee on delivered energy

# --- study settings ---
DEFAULT_SIMULATION_DAYS = 365  # CONVENTION: one full year
DEFAULT_RANDOM_SEED = 1  # CONVENTION: fixed so a run repeats exactly unless the seed is changed
SOFTWARE_VERSION = "0.1.0"  # CONVENTION: saved with each run; matches pyproject.toml
ALLOWED_ORIGINS = ("http://localhost:5173",)  # PLACEHOLDER: web addresses allowed to call the API
HISTORY_DATABASE_PATH = "data/history.db"  # CONVENTION: the run history file; .db is ignored by Git
REPORT_FOLDER = "data/reports"  # CONVENTION: where Excel reports are kept; ignored by Git
DEFAULT_ROUTINE_DIVERSITY = 0.5  # PLACEHOLDER: 0 = identical routines, 1 = very different (slider)
DEFAULT_LOAD_SIZE_DIVERSITY = 0.5  # PLACEHOLDER: 0 = identical loads, 1 = very different (slider)
COHORT_SHARE_TOLERANCE_PERCENT = 0.01  # CONVENTION: rounding allowed when shares must add up to 100

# --- appliance ownership (assumption B13) ---
DEFAULT_FRIDGE_OWNERSHIP_PERCENT = 15.0  # PLACEHOLDER: share of a cohort's houses that own a fridge
DEFAULT_TV_OWNERSHIP_PERCENT = 40.0  # PLACEHOLDER: share of a cohort's houses that own a TV

# --- daily routines for synthetic demand (assumption B4) ---
# Energy a typical house uses in each hour of the day, 00:00 to 23:00 (Wh per hour).
# Shapes follow the qualitative evening and early-morning load in Aswat et al. Fig. 15.
# fmt: off
ROUTINE_HOURLY_WATT_HOURS = {  # PLACEHOLDER: lights and phone only, no TV or fridge (those are added below)
	"typical": (
		0.5, 0.5, 0.5, 0.5, 0.5, 10.0, 10.0, 0.5, 0.5, 0.5, 0.5, 0.5,
		0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 9.0, 9.0, 9.0, 6.0, 3.0, 0.5,
	),
	"early_bed": (
		0.5, 0.5, 0.5, 0.5, 0.5, 10.0, 6.0, 0.5, 0.5, 0.5, 0.5, 0.5,
		0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 9.0, 9.0, 3.0, 0.5, 0.5, 0.5,
	),
	"late_evening": (
		3.0, 0.5, 0.5, 0.5, 0.5, 10.0, 10.0, 0.5, 0.5, 0.5, 0.5, 0.5,
		0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 9.0, 9.0, 9.0, 9.0, 6.0, 6.0,
	),
}
# what a 20 W TV adds on top of each routine, only in houses that own one (assumption B14)
TV_EXTRA_HOURLY_WATT_HOURS = {  # PLACEHOLDER: hours watched are invented; 20 W is from Aswat et al. Table 3
	"typical": (
		0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
		0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 10.0, 20.0, 10.0, 0.0, 0.0,
	),
	"early_bed": (
		0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
		0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 10.0, 10.0, 0.0, 0.0, 0.0, 0.0,
	),
	"late_evening": (
		0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
		0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 20.0, 20.0, 20.0, 20.0, 10.0,
	),
}
# fmt: on
FRIDGE_RATED_WATTS = 55.0  # SOURCE: Aswat et al. Table 3
FRIDGE_DUTY_FRACTION = 0.5  # PLACEHOLDER: share of each hour the compressor runs (assumption B14)
FRIDGE_WH_PER_HOUR = FRIDGE_RATED_WATTS * FRIDGE_DUTY_FRACTION  # CONVENTION: Wh used per hour
FRIDGE_HOURLY_WATT_HOURS = [FRIDGE_WH_PER_HOUR] * 24  # CONVENTION: same in every hour
# how often each routine happens on a day when the routine slider is at one
ROUTINE_MIX = {"typical": 0.5, "early_bed": 0.25, "late_evening": 0.25}  # PLACEHOLDER
TYPICAL_ROUTINE_NAME = "typical"  # PLACEHOLDER: routine of every house when the slider is zero
# PLACEHOLDER: low = houses keep very different habits, high = every house follows the mix
HABIT_CONCENTRATION = 3.0  # PLACEHOLDER (assumption B15)
MAX_LOAD_SIZE_SPREAD = 0.6  # PLACEHOLDER: log-scale spread of load sizes at slider one

# --- location and clear-sky solar ---
# PLACEHOLDER: near Ermelo; replace both with the surveyed village position
VILLAGE_LATITUDE_DEGREES = -26.53  # PLACEHOLDER: degrees, south is negative
VILLAGE_LONGITUDE_DEGREES = 29.98  # PLACEHOLDER: degrees, east is positive
# PLACEHOLDER: average share of clear-sky output after clouds, panel tilt and losses
CLEAR_SKY_OUTPUT_FRACTION = 0.7  # PLACEHOLDER: between 0 and 1

# --- measured solar data (PVGIS) ---
CACHE_DIRECTORY = "data/cache"  # CONVENTION: downloaded data is kept here and never committed
# SOURCE: PVGIS non-interactive API
PVGIS_BASE_URL = "https://re.jrc.ec.europa.eu/api/v5_3/seriescalc"  # SOURCE: PVGIS 5.3
PVGIS_START_YEAR = 2005  # PLACEHOLDER: first year averaged into the typical year
PVGIS_END_YEAR = 2020  # PLACEHOLDER: last year averaged into the typical year
PVGIS_PEAK_POWER_KILOWATTS = 1.0  # CONVENTION: one kW panel, so watts out equal factor times 1000
PVGIS_SYSTEM_LOSS_PERCENT = 14.0  # SOURCE: PVGIS default for wiring, heat and dirt losses
PVGIS_USE_OPTIMAL_ANGLES = True  # PLACEHOLDER: panels tilted for the best yearly output
PVGIS_TIMEOUT_SECONDS = 60  # CONVENTION: give up on a slow download after this long

# --- uploaded demand files ---
# fmt: off
UPLOAD_DEFAULT_UNIT = "Wh"  # CONVENTION: energy per row unless the engineer says kWh
UPLOAD_UNIT_TO_WATT_HOURS = {"Wh": 1.0, "kWh": 1000.0}  # CONVENTION: the engine always uses Wh
UPLOAD_TIMESTAMP_COLUMN_NAMES = ("timestamp", "time", "datetime", "date_time")  # CONVENTION: headers
UPLOAD_HOUSE_COLUMN_NAMES = ("house_id", "house", "household", "household_id")  # CONVENTION: headers
UPLOAD_ENERGY_COLUMN_NAMES = ("watt_hours", "wh", "energy", "demand")  # CONVENTION: headers
MAX_PLAUSIBLE_HOURLY_WATT_HOURS = 500.0  # SOURCE: Aswat et al., 500 W maximum per picogrid
MAX_PROBLEMS_SHOWN = 5  # CONVENTION: show the first few errors, a long list is hard to read
# fmt: on

# --- house locations ---
# fmt: off
EARTH_RADIUS_METRES = 6_371_000.0  # SOURCE: mean Earth radius
MAX_VILLAGE_SPAN_METRES = 20_000.0  # PLACEHOLDER: houses further apart than this are probably a typing error
LOCATION_LATITUDE_COLUMN_NAMES = ("latitude", "lat")  # CONVENTION: accepted headers
LOCATION_LONGITUDE_COLUMN_NAMES = ("longitude", "lon", "lng", "long")  # CONVENTION: accepted headers
LOCATION_COHORT_COLUMN_NAMES = ("cohort", "group", "type")  # CONVENTION: accepted headers
# fmt: on

# --- cables ---
# fmt: off
CABLE_RESISTIVITY_OHM_SQUARE_MM_PER_METRE = {  # SOURCE: standard values at 20 C (IEC 60228)
	"copper": 0.017241,
	"aluminium": 0.028264,
}
CABLE_RESISTANCE_WARM_FACTOR = 1.1  # PLACEHOLDER: cables run warmer than 20 C, which raises resistance
# each row: material, cross-section in mm2, safe current in A, cost in R per metre
CABLE_TABLE = (  # PLACEHOLDER: every number in this table is invented until supplier data exists
	("copper", 1.5, 16.0, 12.0),
	("copper", 2.5, 22.0, 18.0),
	("copper", 4.0, 30.0, 28.0),
	("copper", 6.0, 38.0, 40.0),
	("copper", 10.0, 52.0, 65.0),
	("copper", 16.0, 70.0, 100.0),
	("copper", 25.0, 90.0, 160.0),
	("aluminium", 16.0, 55.0, 35.0),
	("aluminium", 25.0, 72.0, 50.0),
	("aluminium", 35.0, 88.0, 68.0),
	("aluminium", 50.0, 105.0, 90.0),
)
# fmt: on

# --- converters ---
CONVERTER_EFFICIENCY = 0.90  # PLACEHOLDER: fraction of the power in that comes out of one converter
CONVERTER_STANDBY_WATTS = 0.5  # PLACEHOLDER: what a connected converter draws while doing nothing
CONVERTER_RATED_WATTS = PICOGRID_MAX_POWER_WATTS  # PLACEHOLDER: most power in

# --- network layouts ---
# fmt: off
MAX_LOSS_FRACTION = 0.10  # PLACEHOLDER: most of the energy sent that the cables may lose as heat
CABLE_ROUTE_FACTOR = 1.2  # PLACEHOLDER: cable runs are longer than the straight line between two houses
DEFAULT_LAYOUT_CABLE_NAME = "copper 4 mm2"  # PLACEHOLDER: cable used when the engineer does not choose
MIN_CABLE_LENGTH_METRES = 1.0  # PLACEHOLDER: shortest cable laid, for a house right beside a junction
# fmt: on

# --- electrical limits and the flow solver ---
# fmt: off
BUS_VOLTAGE_VOLTS = 12.0  # SOURCE: Peco 12 V picogrid; PLACEHOLDER for a shared network
MAX_VOLTAGE_DEVIATION_FRACTION = 0.05  # PLACEHOLDER: allowed sag below the bus voltage; check SANS 10142-1
MAX_EXTRA_LOW_VOLTAGE_VOLTS = 50.0  # PLACEHOLDER: top of extra-low voltage (SANS 10142-1); check before use
FLOW_TOLERANCE_VOLTS = 1e-9  # CONVENTION: the solver stops when no voltage moves by more than this
FLOW_MAX_ITERATIONS = 100  # CONVENTION: sweeps tried before an hour is called not converged
FLOW_COLLAPSE_VOLTAGE_FRACTION = 0.1  # CONVENTION: a node below this share of the bus voltage has collapsed
# fmt: on

# --- trade matching ---
# fmt: off
MATCH_TOLERANCE = 1e-12  # CONVENTION: the matcher stops when its shares move less than this
MATCH_MAX_ITERATIONS = 50  # CONVENTION: loss-balancing passes tried in one hour
MATCH_CABLE_ROUNDS = 40  # CONVENTION: times the trade is cut back to fit the cable limits
MATCH_LOADING_TOLERANCE = 1e-9  # CONVENTION: cable loading above 1 by more than this counts as overloaded
MAX_PATH_LOSS_FRACTION = 0.99  # CONVENTION: the most of a watt-hour that cable loss may take before the trade is dropped
TYPICAL_TRADE_WATT_HOURS = 10.0  # PLACEHOLDER: size of a typical trade between two houses in an hour
TRADE_CAPACITY_MARGIN = 0.02  # PLACEHOLDER: share of each cable's limit kept free for loss and voltage sag
# fmt: on

# --- wallets ---
FIRST_SUN_FACTOR = 0.0  # CONVENTION: an hour counts as sunny when the solar factor is above this
BENCHMARK_MAX_HOUSES = 50  # CONVENTION: larger clusters are refused
CHUNK_HOURS = 7 * 24  # CONVENTION: hours held in memory at once when a long run is split
WALLET_TOLERANCE_RAND = 1e-12  # CONVENTION: rounding allowed when a wallet is spent to zero
WALLET_ROUNDS = 5  # CONVENTION: times a request is shrunk to fit a wallet
WALLET_STARTING_BALANCE_RAND = 50.0  # PLACEHOLDER: prepaid credit each house starts with
HOURLY_SAMPLE_HOUSES = 100  # PLACEHOLDER: houses whose hours are recorded for the Excel report (F1)
CSV_HOUSES_PER_PASS = 50  # PLACEHOLDER: houses recorded at once when exporting every house

# --- costs (all PLACEHOLDERS until Peco quotes arrive) ---
PV_COST_RAND_PER_WATT = 12.0  # PLACEHOLDER: installed cost of solar panels
PV_LIFETIME_YEARS = 20  # PLACEHOLDER: years a panel lasts
BATTERY_COST_RAND_PER_WATT_HOUR = 4.0  # PLACEHOLDER: installed cost of battery storage
BATTERY_LIFETIME_YEARS = 10  # PLACEHOLDER: years a battery lasts
CABLE_LIFETIME_YEARS = 25  # PLACEHOLDER: years a cable lasts
DISCOUNT_RATE = 0.10  # PLACEHOLDER: yearly rate used to spread equipment cost over its life

# --- service target ---
ALLOWED_UNMET_DEMAND_FRACTION = 0.05  # PLACEHOLDER: share of demand allowed to go unserved
SIZING_TOLERANCE = 1e-6  # CONVENTION: demand share allowed over target for rounding
HARM_MONEY_RAND = 1e-6  # CONVENTION: a net bill above this (rand) is worse than standalone
HARM_SERVICE_WH = 1e-6  # CONVENTION: more unmet demand than this (Wh) is worse
