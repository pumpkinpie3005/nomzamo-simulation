"""Checks the ring builder: a flattened loop whose spare cable is still paid for."""

import numpy as np
import pytest

from backend.app.engine.ring_layout_builder import RingLayoutBuilder
from backend.app.engine.tree_layout_builder import TreeLayoutBuilder
from backend.tests.layout_examples import (
	assembler,
	assert_valid_network,
	locations_from_metres,
	random_village,
)

SQUARE = [[100.0, 0.0], [0.0, 100.0], [-100.0, 0.0], [0.0, -100.0]]  # four houses round a square
CABLE = "c"


def test_a_square_ring_flattens_to_three_cables_and_one_spare_cable():
	network = RingLayoutBuilder(assembler()).build(locations_from_metres(SQUARE), CABLE)

	assert_valid_network(network, 4)
	assert network.segment_count == 3
	assert np.allclose(network.segments.lengths_metres(), np.hypot(100.0, 100.0))
	assert not network.is_exact


def test_the_spare_cable_of_the_ring_is_paid_for():
	network = RingLayoutBuilder(assembler()).build(locations_from_metres(SQUARE), CABLE)
	tree = TreeLayoutBuilder(assembler()).build(locations_from_metres(SQUARE), CABLE)
	one_cable = network.segments.capital_cost_rand() / 3

	assert np.isclose(network.capital_cost_rand(), 4 * one_cable)
	assert tree.capital_cost_rand() < network.capital_cost_rand() + 1e-9


def test_the_open_link_is_on_the_far_side_from_the_root():
	houses = [[0.0, 10.0], [100.0, 0.0], [0.0, -100.0], [-100.0, 0.0], [-50.0, 80.0]]
	network = RingLayoutBuilder(assembler()).build(locations_from_metres(houses), CABLE)

	assert_valid_network(network, 5)
	assert network.root == 0
	assert network.depths().max() == 2  # two arms of two houses each, not one long arm of four


def test_a_ring_of_many_houses_is_valid_and_quick():
	network = RingLayoutBuilder(assembler()).build(random_village(20_000), CABLE)

	assert_valid_network(network, 20_000)


def test_a_ring_needs_three_houses():
	with pytest.raises(ValueError, match="at least 3"):
		RingLayoutBuilder(assembler()).build(locations_from_metres([[0, 0], [10, 0]]), CABLE)


def test_the_open_link_is_not_next_to_a_root_that_sits_at_the_start_of_the_angle_order():
	outer = [[200.0, 0.0], [100.0, 170.0], [-100.0, 170.0], [-100.0, -170.0], [100.0, -170.0]]
	network = RingLayoutBuilder(assembler()).build(
		locations_from_metres(outer + [[-1.0, -0.1]]), CABLE
	)
	assert network.root == 5
	assert (
		network.depths() == 1
	).sum() == 2  # both neighbours on the ring hang straight off the root
