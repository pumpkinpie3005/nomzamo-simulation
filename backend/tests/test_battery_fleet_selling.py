"""Checks how much a battery can give away or must take in, using the reference battery.

Reference: 100 Wh, usable from 20 Wh, 90% efficient each way, charge limit 50 W, discharge limit 100 W,
starting at 50 Wh.
"""

import numpy as np
import pytest

from backend.tests.reference_equipment import reference_battery


def test_energy_above_the_reserve_can_be_given_away_after_the_discharge_loss():
	# 50 Wh stored, reserve 30 Wh: 20 Wh above it, 90% delivered = 18 Wh
	assert reference_battery().deliverable_above([30.0], [0.0]).tolist() == pytest.approx([18.0])


def test_a_reserve_below_the_minimum_charge_still_leaves_the_minimum():
	# the floor is the 20 Wh minimum, so 30 Wh above it, 90% delivered = 27 Wh
	assert reference_battery().deliverable_above([5.0], [0.0]).tolist() == pytest.approx([27.0])


def test_nothing_is_given_when_the_battery_is_at_or_below_the_reserve():
	assert reference_battery().deliverable_above([50.0], [0.0]).tolist() == [0.0]
	assert reference_battery().deliverable_above([80.0], [0.0]).tolist() == [0.0]


def test_power_already_used_this_hour_comes_off_the_discharge_limit():
	# 27 Wh could be given, but 95 of the 100 W limit is already used
	assert reference_battery().deliverable_above([5.0], [95.0]).tolist() == pytest.approx([5.0])
	assert reference_battery().deliverable_above([5.0], [120.0]).tolist() == [0.0]


def test_the_energy_needed_to_reach_a_target_includes_the_charge_loss():
	# 50 Wh to 68 Wh is 18 Wh stored, which takes 20 Wh at the terminals
	assert reference_battery().charge_needed_to_reach([68.0]).tolist() == pytest.approx([20.0])


def test_charging_to_the_target_is_held_to_the_charge_power_and_the_top_charge():
	# 50 W limit; a target above the 100 Wh top is cut to 100 Wh (55.6 Wh offered) then to 50 W
	assert reference_battery().charge_needed_to_reach([500.0]).tolist() == pytest.approx([50.0])
	assert reference_battery(max_charge_power_watts=500.0).charge_needed_to_reach(
		[500.0]
	).tolist() == pytest.approx([50.0 / 0.9])


def test_a_target_at_or_below_the_stored_energy_needs_no_charge():
	assert reference_battery().charge_needed_to_reach([50.0]).tolist() == [0.0]
	assert reference_battery().charge_needed_to_reach([10.0]).tolist() == [0.0]


def test_a_copy_has_the_same_charge_but_moves_on_its_own():
	battery = reference_battery()
	twin = battery.copy()

	twin.charge(np.array([20.0]))

	assert battery.stored_watt_hours.tolist() == [50.0]
	assert twin.stored_watt_hours.tolist() == pytest.approx([68.0])


def test_each_house_gets_its_own_answer():
	battery = reference_battery(
		capacity_watt_hours=[100.0, 200.0], starting_state_of_charge_fraction=0.5
	)

	# stored 50 and 100; floors 20 and 40; reserve 0 so floors rule: 30 and 60 above, x0.9
	assert battery.deliverable_above([0.0, 0.0], [0.0, 0.0]).tolist() == pytest.approx([27.0, 54.0])
