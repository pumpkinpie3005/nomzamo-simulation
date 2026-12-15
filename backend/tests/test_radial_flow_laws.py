"""Checks the flow solver against the laws of physics on random trees, using plain loops as the referee."""

import time

import numpy as np
import pytest

from backend.app.engine.radial_flow_solver import RadialFlowSolver
from backend.tests.flow_examples import network_with_lengths, random_network, random_power

BUS = 48.0  # high enough that random loads are well within what the cables can deliver
CASES = [(8, 1), (25, 2), (60, 3)]  # node count and random seed


def solved(node_count, seed, hours=3):
	# a random tree, random powers and the solver's answer
	network = random_network(node_count, seed)
	power = random_power(network, hours, seed + 100)

	return network, power, RadialFlowSolver(network, BUS).solve(power)


def parent_of(network, node):
	# the node one step towards the root, found from the path
	return int(network.path_to_root(node)[1])


@pytest.mark.parametrize(("node_count", "seed"), CASES)
def test_current_into_every_node_equals_current_out(node_count, seed):
	# Kirchhoff's current law: what a node injects plus what its children send up goes to its parent
	network, power, result = solved(node_count, seed)
	currents = result.segment_currents
	voltages = result.node_voltages
	for node in range(1, node_count):
		from_children = sum(
			currents[:, child - 1]
			for child in range(1, node_count)
			if parent_of(network, child) == node
		)
		own = power[:, node] / voltages[:, node]
		assert np.allclose(currents[:, node - 1], own + from_children, atol=1e-9)


@pytest.mark.parametrize(("node_count", "seed"), CASES)
def test_the_voltage_step_over_every_cable_is_current_times_resistance(node_count, seed):
	# Ohm's law, segment by segment
	network, _, result = solved(node_count, seed)
	resistance = network.segments.loop_resistance_ohms()
	for node in range(1, node_count):
		step = result.node_voltages[:, node] - result.node_voltages[:, parent_of(network, node)]
		assert np.allclose(
			step, result.segment_currents[:, node - 1] * resistance[node - 1], atol=1e-8
		)


@pytest.mark.parametrize(("node_count", "seed"), CASES)
def test_power_in_equals_power_out_plus_cable_loss(node_count, seed):
	# energy conservation: the root's power plus every other node's power is exactly the heat in the cables
	_, power, result = solved(node_count, seed)
	others = power[:, 1:].sum(axis=-1)

	assert result.converged.all()
	assert np.allclose(result.root_injection_watts() + others, result.total_loss_watts(), atol=1e-9)


def test_the_loss_in_each_cable_is_current_squared_times_resistance():
	network, _, result = solved(25, 2)
	resistance = network.segments.loop_resistance_ohms()

	assert np.allclose(result.segment_losses_watts, result.segment_currents**2 * resistance)


def test_each_hour_solved_together_matches_the_hour_solved_alone():
	network = random_network(25, 5)
	power = random_power(network, 4, 6)
	solver = RadialFlowSolver(network, BUS)
	together = solver.solve(power).node_voltages

	for hour in range(4):
		assert np.allclose(together[hour], solver.solve(power[hour]).node_voltages[0], atol=1e-8)


def test_a_chain_sags_more_at_the_far_end_than_the_near_end():
	chain = network_with_lengths([-1, 0, 1, 2], [50.0, 50.0, 50.0])
	result = RadialFlowSolver(chain, BUS).solve([[0.0, -10.0, -10.0, -10.0]])
	voltages = result.node_voltages[0]

	assert voltages[0] > voltages[1] > voltages[2] > voltages[3]


def test_a_large_star_of_houses_is_solved_quickly():
	houses = 100_000
	parents = np.append(np.full(houses, houses), -1)
	network = network_with_lengths(parents, np.full(houses, 20.0), houses)
	power = np.full((24, houses + 1), -0.5)

	start = time.perf_counter()
	result = RadialFlowSolver(network, BUS).solve(power)

	assert result.converged.all()
	assert time.perf_counter() - start < 10.0
