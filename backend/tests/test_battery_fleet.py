"""Checks BatteryFleet against hand calculations. A fleet of one house is the oracle.

Reference battery: 100 Wh, usable between 20% and 100%, 90% efficient each way,
charge limit 50 W, discharge limit 100 W, starting half full (50 Wh), one hour steps.
"""

import numpy as np
import pytest

from backend.app.engine.battery_fleet import BatteryFleet


def reference_battery(**changes):
	# one 100 Wh battery; tests override only what they are checking
	settings = {
		"capacity_watt_hours": [100.0],
		"charge_efficiency": 0.9,
		"discharge_efficiency": 0.9,
		"min_state_of_charge_fraction": 0.2,
		"max_state_of_charge_fraction": 1.0,
		"max_charge_power_watts": 50.0,
		"max_discharge_power_watts": 100.0,
		"starting_state_of_charge_fraction": 0.5,
		"step_hours": 1.0,
	}
	settings.update(changes)

	return BatteryFleet(**settings)


def test_battery_starts_at_the_requested_charge():
	battery = reference_battery()

	assert battery.stored_watt_hours.tolist() == pytest.approx([50.0])
	assert battery.state_of_charge_fraction().tolist() == pytest.approx([0.5])


def test_charging_stores_the_energy_after_charge_losses():
	# 20 Wh offered, 90% stored: 50 + 18 = 68 Wh
	battery = reference_battery()

	accepted_watt_hours = battery.charge(np.array([20.0]))

	assert accepted_watt_hours.tolist() == pytest.approx([20.0])
	assert battery.stored_watt_hours.tolist() == pytest.approx([68.0])


def test_charging_is_limited_by_the_charge_power():
	# 80 Wh offered but 50 W for one hour is 50 Wh; stores 45
	battery = reference_battery()

	accepted_watt_hours = battery.charge(np.array([80.0]))

	assert accepted_watt_hours.tolist() == pytest.approx([50.0])
	assert battery.stored_watt_hours.tolist() == pytest.approx([95.0])


def test_charging_stops_when_the_battery_is_full():
	# 95 Wh stored leaves 5 Wh of space, which takes 5 / 0.9 Wh of input
	battery = reference_battery(starting_state_of_charge_fraction=0.95)

	accepted_watt_hours = battery.charge(np.array([20.0]))

	assert accepted_watt_hours.tolist() == pytest.approx([5.0 / 0.9])
	assert battery.stored_watt_hours.tolist() == pytest.approx([100.0])


def test_discharging_removes_the_energy_plus_discharge_losses():
	# 20 Wh delivered costs 20 / 0.9 stored: 50 - 22.222 = 27.778 Wh
	battery = reference_battery()

	delivered_watt_hours = battery.discharge(np.array([20.0]))

	assert delivered_watt_hours.tolist() == pytest.approx([20.0])
	assert battery.stored_watt_hours.tolist() == pytest.approx([50.0 - 20.0 / 0.9])


def test_discharging_stops_at_the_minimum_charge():
	# 30 Wh usable (50 down to 20) gives 27 Wh at 90%; 40 Wh requested
	battery = reference_battery()

	delivered_watt_hours = battery.discharge(np.array([40.0]))

	assert delivered_watt_hours.tolist() == pytest.approx([27.0])
	assert battery.stored_watt_hours.tolist() == pytest.approx([20.0])


def test_discharging_is_limited_by_the_discharge_power():
	battery = reference_battery(capacity_watt_hours=[1000.0], max_discharge_power_watts=60.0)

	delivered_watt_hours = battery.discharge(np.array([150.0]))

	assert delivered_watt_hours.tolist() == pytest.approx([60.0])


def test_a_half_hour_step_halves_the_energy_the_power_limit_allows():
	battery = reference_battery(step_hours=0.5)

	accepted_watt_hours = battery.charge(np.array([80.0]))

	assert accepted_watt_hours.tolist() == pytest.approx([25.0])


def test_each_house_has_its_own_battery():
	battery = reference_battery(capacity_watt_hours=[100.0, 200.0, 50.0])

	battery.charge(np.array([10.0, 10.0, 10.0]))

	assert battery.stored_watt_hours.tolist() == pytest.approx([59.0, 109.0, 34.0])


def test_a_house_with_no_battery_stores_and_gives_nothing():
	battery = reference_battery(capacity_watt_hours=[0.0, 100.0])

	accepted_watt_hours = battery.charge(np.array([30.0, 30.0]))
	delivered_watt_hours = battery.discharge(np.array([30.0, 30.0]))

	assert accepted_watt_hours[0] == 0.0
	assert delivered_watt_hours[0] == 0.0
	assert battery.state_of_charge_fraction()[0] == 0.0


