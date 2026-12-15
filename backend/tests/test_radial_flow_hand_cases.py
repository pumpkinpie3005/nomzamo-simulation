"""Checks the flow solver against a two-node circuit worked out by hand with the quadratic formula."""

import numpy as np
import pytest

from backend.app.engine.radial_flow_solver import RadialFlowSolver
from backend.tests.flow_examples import network_with_lengths

BUS = 12.0


def two_nodes():
	# a root and one house on 100 m of cable, 2 x 100 x 0.0172 / 2.5 = 1.376 ohms out and back
	return network_with_lengths([-1, 0], [100.0])


def test_the_cable_resistance_is_the_hand_value():
	assert np.isclose(two_nodes().segments.loop_resistance_ohms()[0], 1.376)


def test_a_10_watt_load_on_a_long_cable_sags_as_the_quadratic_says():
	# V1 = (12 + sqrt(144 - 4 x 10 x 1.376)) / 2 = 10.7159 V, I = 10 / 10.7159 = 0.9332 A
	result = RadialFlowSolver(two_nodes(), BUS).solve([[0.0, -10.0]])

	assert np.isclose(result.node_voltages[0, 1], 10.7159, atol=1e-3)
	assert np.isclose(result.segment_currents[0, 0], -0.9332, atol=1e-3)
	assert np.isclose(result.total_loss_watts()[0], 1.1983, atol=1e-3)
	assert result.converged.all()


def test_a_10_watt_generator_lifts_the_voltage_at_its_house():
	# V1 = (12 + sqrt(144 + 55.04)) / 2 = 13.0541 V, current flows towards the root
	result = RadialFlowSolver(two_nodes(), BUS).solve([[0.0, 10.0]])

	assert np.isclose(result.node_voltages[0, 1], 13.0541, atol=1e-3)
	assert result.segment_currents[0, 0] > 0


def test_the_root_has_to_supply_the_load_and_the_loss():
	# the root puts in what the house takes plus what the cable loses: 10 + 1.1983 = 11.1983 W
	result = RadialFlowSolver(two_nodes(), BUS).solve([[0.0, -10.0]])

	assert np.isclose(result.root_injection_watts()[0], 11.1983, atol=1e-3)


def test_no_power_means_bus_voltage_everywhere_and_no_loss():
	result = RadialFlowSolver(two_nodes(), BUS).solve([[0.0, 0.0]])

	assert result.node_voltages.tolist() == [[BUS, BUS]]
	assert result.total_loss_watts().tolist() == [0.0]


def test_a_load_too_big_for_the_cable_is_reported_as_not_converged():
	# 4 x 1.376 x P must stay below 144, so P above 26.2 W cannot be delivered at all
	result = RadialFlowSolver(two_nodes(), BUS).solve([[0.0, -10.0], [0.0, -40.0]])

	assert result.converged.tolist() == [True, False]


def test_the_roots_own_power_entry_is_ignored():
	solver = RadialFlowSolver(two_nodes(), BUS)

	assert np.allclose(
		solver.solve([[500.0, -10.0]]).node_voltages, solver.solve([[0.0, -10.0]]).node_voltages
	)


@pytest.mark.parametrize("bad_power", [[[0.0, -1.0, 0.0]], [[0.0, np.nan]]])
def test_wrong_size_or_nan_power_is_a_plain_error(bad_power):
	with pytest.raises(ValueError, match="nodes|finite"):
		RadialFlowSolver(two_nodes(), BUS).solve(bad_power)


def test_a_bus_voltage_of_zero_is_refused():
	with pytest.raises(ValueError, match="above 0"):
		RadialFlowSolver(two_nodes(), 0.0)


def test_a_node_below_the_collapse_share_of_the_bus_voltage_is_not_converged():
	# the 10 W load settles at 10.7159 V, which is 89% of 12 V, so a 95% collapse line catches it
	result = RadialFlowSolver(two_nodes(), BUS, collapse_fraction=0.95).solve([[0.0, -10.0]])

	assert result.converged.tolist() == [False]
