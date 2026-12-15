"""Checks the hourly dispatch against hand calculations and energy balance.

Order each hour: solar serves the load, then the battery serves what is left, then demand
is unmet. Spare solar charges the battery, then is curtailed. Reference battery as in
reference_equipment.py: 50 Wh stored, 20 Wh floor, 90% efficient, 50 W charge limit.
"""

import numpy as np
import pytest

from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine
from backend.app.engine.pv_fleet import PvFleet
from backend.tests.reference_equipment import reference_battery


def run_one_house(solar_factors, demand, pv_rating_watts=100.0, **battery_changes):
	# one house, one column; each list entry is one hour
	pv_fleet = PvFleet(rated_peak_watts=[pv_rating_watts])
	battery_fleet = reference_battery(**battery_changes)
	solar = np.array(solar_factors, dtype=float).reshape(-1, 1)
	load = np.array(demand, dtype=float).reshape(-1, 1)

	return HourlyDispatchEngine().run(pv_fleet, battery_fleet, load, solar)


def first_hour(result, series_name):
	# the value of one series in the first hour of the first house

	return float(result.hourly(series_name)[0, 0])


def test_night_demand_is_served_from_the_battery():
	# no sun, 10 Wh wanted: battery gives 10, stored falls by 10 / 0.9
	result = run_one_house([0.0], [10.0])

	assert first_hour(result, "demand_served_watt_hours") == pytest.approx(10.0)
	assert first_hour(result, "discharge_watt_hours") == pytest.approx(10.0)
	assert first_hour(result, "unmet_demand_watt_hours") == 0.0
	assert first_hour(result, "stored_watt_hours") == pytest.approx(50.0 - 10.0 / 0.9)


def test_spare_solar_charges_the_battery_and_the_rest_is_curtailed():
	# 100 W of sun, 30 Wh wanted: 70 spare, battery takes 50 (power limit), 20 curtailed
	result = run_one_house([1.0], [30.0])

	assert first_hour(result, "demand_served_watt_hours") == pytest.approx(30.0)
	assert first_hour(result, "charge_watt_hours") == pytest.approx(50.0)
	assert first_hour(result, "curtailment_watt_hours") == pytest.approx(20.0)
	assert first_hour(result, "stored_watt_hours") == pytest.approx(95.0)


def test_solar_covers_what_it_can_and_the_battery_covers_the_rest():
	# 20 W of sun, 30 Wh wanted: solar gives 20, battery gives 10
	result = run_one_house([0.2], [30.0])

	assert first_hour(result, "discharge_watt_hours") == pytest.approx(10.0)
	assert first_hour(result, "unmet_demand_watt_hours") == 0.0
	assert first_hour(result, "charge_watt_hours") == 0.0


def test_demand_is_unmet_when_the_battery_is_at_its_floor():
	result = run_one_house([0.0], [10.0], starting_state_of_charge_fraction=0.2)

	assert first_hour(result, "unmet_demand_watt_hours") == pytest.approx(10.0)
	assert first_hour(result, "demand_served_watt_hours") == 0.0


def test_part_of_the_demand_is_unmet_when_the_battery_runs_low():
	# usable 30 Wh gives 27 Wh at 90%; 40 Wh wanted, so 13 unmet
	result = run_one_house([0.0], [40.0])

	assert first_hour(result, "demand_served_watt_hours") == pytest.approx(27.0)
	assert first_hour(result, "unmet_demand_watt_hours") == pytest.approx(13.0)


def test_a_house_with_no_battery_wastes_its_spare_solar():
	result = run_one_house([1.0], [30.0], capacity_watt_hours=[0.0])

	assert first_hour(result, "curtailment_watt_hours") == pytest.approx(70.0)
	assert first_hour(result, "unmet_demand_watt_hours") == 0.0


def test_state_of_charge_is_recorded_at_the_end_of_each_hour():
	# charge to 95 Wh in hour one, then 10 Wh drawn at night leaves 95 - 11.111
	result = run_one_house([1.0, 0.0], [30.0, 10.0])

	assert result.hourly("stored_watt_hours")[:, 0].tolist() == pytest.approx(
		[95.0, 95.0 - 10.0 / 0.9]
	)
	assert result.hourly("state_of_charge_fraction")[0, 0] == pytest.approx(0.95)


