"""Unit conversions. The engine works in watts and watt-hours (assumption A2).

These are used only at the edges, where people type or read kWh and R per kWh.
"""

WATT_HOURS_PER_KILOWATT_HOUR = 1000.0  # CONVENTION: SI definition, not an engineering choice


def watt_hours_to_kilowatt_hours(energy_watt_hours):
	# screens and Excel show kWh, the engine keeps Wh

	return energy_watt_hours / WATT_HOURS_PER_KILOWATT_HOUR


def kilowatt_hours_to_watt_hours(energy_kilowatt_hours):
	# users type kWh, the engine needs Wh

	return energy_kilowatt_hours * WATT_HOURS_PER_KILOWATT_HOUR


def rand_per_kilowatt_hour_to_rand_per_watt_hour(price_rand_per_kilowatt_hour):
	# tariffs are typed in R/kWh but multiplied by energy in Wh inside the engine

	return price_rand_per_kilowatt_hour / WATT_HOURS_PER_KILOWATT_HOUR


def energy_watt_hours_from_power(power_watts, step_hours):
	# power held for one step; with a one hour step the numbers are equal (assumption A1)

	return power_watts * step_hours
