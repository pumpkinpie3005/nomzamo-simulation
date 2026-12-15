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


def test_two_independent_houses_match_each_house_run_alone():
	# the two-house baseline: no network, so neither house can affect the other
	solar = np.array([[0.0, 0.0], [1.0, 0.3], [0.5, 0.0], [0.0, 1.0]])
	demand = np.array([[10.0, 5.0], [20.0, 40.0], [30.0, 10.0], [25.0, 15.0]])
	ratings = [100.0, 60.0]
	together = HourlyDispatchEngine().run(
		PvFleet(rated_peak_watts=ratings),
		reference_battery(capacity_watt_hours=[100.0, 80.0]),
		demand,
		solar,
	)

	for house, rating, capacity in [(0, 100.0, 100.0), (1, 60.0, 80.0)]:
		alone = HourlyDispatchEngine().run(
			PvFleet(rated_peak_watts=[rating]),
			reference_battery(capacity_watt_hours=[capacity]),
			demand[:, [house]],
			solar[:, [house]],
		)
		for series in ("unmet_demand_watt_hours", "curtailment_watt_hours", "stored_watt_hours"):
			assert together.hourly(series)[:, house].tolist() == pytest.approx(
				alone.hourly(series)[:, 0].tolist()
			)


def test_energy_balances_every_hour_for_every_house_on_random_inputs():
	# 60 houses for 30 days: supply side and demand side must both close
	random_numbers = np.random.default_rng(seed=3)
	hours, houses = 24 * 30, 60
	solar = random_numbers.uniform(0.0, 1.0, size=(hours, houses)) * (
		random_numbers.uniform(size=(hours, houses)) > 0.5
	)
	demand = random_numbers.uniform(0.0, 80.0, size=(hours, houses))
	pv_fleet = PvFleet(rated_peak_watts=random_numbers.uniform(0.0, 300.0, size=houses))
	battery_fleet = reference_battery(
		capacity_watt_hours=random_numbers.uniform(0.0, 300.0, size=houses)
	)

	result = HourlyDispatchEngine().run(pv_fleet, battery_fleet, demand, solar)

	supply_error = result.hourly("pv_generation_watt_hours") + result.hourly("discharge_watt_hours")
	supply_error -= result.hourly("demand_served_watt_hours") + result.hourly("charge_watt_hours")
	supply_error -= result.hourly("curtailment_watt_hours")
	demand_error = result.hourly("demand_watt_hours") - result.hourly("demand_served_watt_hours")
	demand_error -= result.hourly("unmet_demand_watt_hours")
	assert np.abs(supply_error).max() < 1e-9
	assert np.abs(demand_error).max() < 1e-9
	assert result.hourly("unmet_demand_watt_hours").min() >= 0.0
	assert result.hourly("curtailment_watt_hours").min() >= 0.0


def test_only_the_chosen_houses_are_recorded_hour_by_hour_but_totals_cover_everyone():
	solar = np.array([[1.0, 0.0, 0.5], [0.0, 0.0, 0.0]])
	demand = np.array([[10.0, 10.0, 10.0], [10.0, 10.0, 10.0]])
	engine = HourlyDispatchEngine()
	everyone = engine.run(
		PvFleet([100.0] * 3), reference_battery(capacity_watt_hours=[100.0] * 3), demand, solar
	)
	sampled = engine.run(
		PvFleet([100.0] * 3),
		reference_battery(capacity_watt_hours=[100.0] * 3),
		demand,
		solar,
		recorded_house_indices=[1],
	)

	assert sampled.hourly("unmet_demand_watt_hours").shape == (2, 1)
	assert sampled.hourly("stored_watt_hours")[:, 0].tolist() == pytest.approx(
		everyone.hourly("stored_watt_hours")[:, 1].tolist()
	)
	assert sampled.total_watt_hours("demand_served_watt_hours").tolist() == pytest.approx(
		everyone.total_watt_hours("demand_served_watt_hours").tolist()
	)


def test_demand_and_solar_must_have_the_same_shape():
	with pytest.raises(ValueError, match="same shape"):
		HourlyDispatchEngine().run(
			PvFleet([100.0]), reference_battery(), np.zeros((3, 1)), np.zeros((2, 1))
		)


def test_fleets_must_have_the_same_number_of_houses_as_the_inputs():
	with pytest.raises(ValueError, match="one column per house"):
		HourlyDispatchEngine().run(
			PvFleet([100.0, 100.0]), reference_battery(), np.zeros((3, 1)), np.zeros((3, 1))
		)


def test_negative_demand_is_rejected():
	with pytest.raises(ValueError, match="cannot be negative"):
		run_one_house([0.5], [-1.0])
