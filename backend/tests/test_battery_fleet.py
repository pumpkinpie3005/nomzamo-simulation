"""Checks BatteryFleet against hand calculations. A fleet of one house is the oracle.

Reference battery: 100 Wh, usable between 20% and 100%, 90% efficient each way,
charge limit 50 W, discharge limit 100 W, starting half full (50 Wh), one hour steps.
"""

import numpy as np
import pytest

from backend.tests.reference_equipment import reference_battery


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


def test_stored_energy_never_leaves_the_allowed_range():
	# 200 random hours across 50 houses with random offers and requests
	random_numbers = np.random.default_rng(seed=1)
	capacities = random_numbers.uniform(20.0, 300.0, size=50)
	battery = reference_battery(capacity_watt_hours=capacities)

	for _ in range(200):
		battery.charge(random_numbers.uniform(0.0, 200.0, size=50))
		battery.discharge(random_numbers.uniform(0.0, 200.0, size=50))
		stored = battery.stored_watt_hours
		assert np.all(stored >= 0.2 * capacities - 1e-9)
		assert np.all(stored <= 1.0 * capacities + 1e-9)


def test_energy_in_and_out_balance_with_the_change_in_storage():
	# stored change = accepted x charge efficiency - delivered / discharge efficiency
	random_numbers = np.random.default_rng(seed=2)
	battery = reference_battery(capacity_watt_hours=np.full(20, 150.0))
	start_watt_hours = battery.stored_watt_hours.sum()
	accepted_total = delivered_total = 0.0

	for _ in range(100):
		accepted_total += battery.charge(random_numbers.uniform(0.0, 100.0, size=20)).sum()
		delivered_total += battery.discharge(random_numbers.uniform(0.0, 100.0, size=20)).sum()

	change = battery.stored_watt_hours.sum() - start_watt_hours
	assert change == pytest.approx(accepted_total * 0.9 - delivered_total / 0.9)


def test_stored_energy_cannot_be_edited_from_outside():
	battery = reference_battery()
	battery.stored_watt_hours[0] = 999.0

	assert battery.stored_watt_hours[0] == pytest.approx(50.0)


def test_count_is_the_number_of_houses():
	assert reference_battery(capacity_watt_hours=[10.0, 20.0]).count == 2


def test_step_length_is_available_to_the_engine():
	assert reference_battery(step_hours=0.5).step_hours == 0.5


def test_wrong_number_of_offers_is_rejected():
	battery = reference_battery(capacity_watt_hours=[100.0, 100.0])

	with pytest.raises(ValueError, match="one value per house"):
		battery.charge(np.array([10.0]))


def test_negative_energy_is_rejected():
	battery = reference_battery()

	with pytest.raises(ValueError, match="cannot be negative"):
		battery.discharge(np.array([-1.0]))


@pytest.mark.parametrize(
	"changes, message",
	[
		({"capacity_watt_hours": [-1.0]}, "Capacity cannot be negative"),
		({"charge_efficiency": 0.0}, "Efficiencies must be above 0"),
		({"discharge_efficiency": 1.2}, "Efficiencies must be above 0"),
		({"min_state_of_charge_fraction": 1.0}, "minimum charge must be below"),
		({"max_state_of_charge_fraction": 1.5}, "between 0 and 1"),
		({"max_charge_power_watts": -5.0}, "Power limits cannot be negative"),
		({"starting_state_of_charge_fraction": 0.1}, "Starting charge must lie"),
		({"step_hours": 0.0}, "Step length must be above 0"),
	],
)
def test_bad_settings_are_rejected_with_a_plain_message(changes, message):
	with pytest.raises(ValueError, match=message):
		reference_battery(**changes)


def test_operating_limits_describe_the_battery_and_are_copies():
	battery = reference_battery(capacity_watt_hours=[100.0, 200.0])
	limits = battery.operating_limits()

	assert limits["min_stored_watt_hours"].tolist() == [20.0, 40.0]
	assert limits["max_stored_watt_hours"].tolist() == [100.0, 200.0]
	assert limits["stored_watt_hours"].tolist() == [50.0, 100.0]
	assert (limits["max_charge_watt_hours"], limits["max_discharge_watt_hours"]) == (50.0, 100.0)
	assert (limits["charge_efficiency"], limits["discharge_efficiency"]) == (0.9, 0.9)

	limits["stored_watt_hours"][:] = 0.0

	assert battery.stored_watt_hours.tolist() == [50.0, 100.0]
