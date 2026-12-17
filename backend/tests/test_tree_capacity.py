"""Checks cable capacities against hand calculations. The 2.5 mm2 cable carries 22 A safely."""

import pytest

from backend.app.engine.tree_capacity import TreeCapacity
from backend.tests.flow_examples import network_with_lengths

BUS = 12.0


def capacity(network, swing=0.05, margin=0.0):
	return TreeCapacity(network, BUS, 1.0, swing, margin).watt_hours_above_each_node()


def test_a_short_cable_is_held_by_the_voltage_allowance_not_the_current_limit():
	# 5 m is 0.0688 ohm; 5% of 12 V is 0.6 V, so 8.72 A, which is 104.65 W (22 A would be 264 W)
	star = network_with_lengths([2, 2, -1], [5.0, 5.0], 2)

	assert capacity(star).tolist() == pytest.approx([104.651, 104.651, 0.0], rel=1e-4)


def test_a_very_short_cable_is_held_by_the_current_limit():
	# 0.1% allowance is 0.012 V, so 1 m (0.01376 ohm) allows 0.87 A; with a big allowance 22 A x 12 V = 264 W rules
	star = network_with_lengths([2, 2, -1], [1.0, 1.0], 2)

	assert capacity(star, swing=1.0).tolist() == pytest.approx([264.0, 264.0, 0.0])


def test_cables_on_one_run_share_the_voltage_allowance():
	# root - A - B, 100 m each (1.376 ohm): the run is 2.752 ohm, so each cable may carry 0.6 / 2.752 = 0.218 A
	chain = network_with_lengths([-1, 0, 1], [100.0, 100.0])

	assert capacity(chain).tolist() == pytest.approx([0.0, 2.616, 2.616], rel=1e-3)


def test_a_short_branch_beside_a_long_one_is_limited_by_its_own_run():
	# A is 100 m from the root with B 100 m beyond; C is 10 m from the root on its own
	tree = network_with_lengths([-1, 0, 1, 0], [100.0, 100.0, 10.0])
	result = capacity(tree)

	assert result[1] == pytest.approx(result[2])  # A and B share the long run
	assert result[3] > 10 * result[1]  # C only has to cover its own 0.1376 ohm


def test_the_margin_takes_a_share_off_every_cable():
	star = network_with_lengths([2, 2, -1], [5.0, 5.0], 2)

	assert capacity(star, margin=0.02).tolist() == pytest.approx(
		[104.651 * 0.98] * 2 + [0.0], rel=1e-4
	)


def test_a_longer_step_gives_proportionally_more_energy():
	star = network_with_lengths([2, 2, -1], [5.0, 5.0], 2)

	half_hour = TreeCapacity(star, BUS, 0.5, 0.05, 0.0).watt_hours_above_each_node()

	assert half_hour.tolist() == pytest.approx([52.326, 52.326, 0.0], rel=1e-4)
