"""Checks the user-drawn layout: exact trees, loops kept as spares, and clear errors for gaps."""

import numpy as np
import pytest

from backend.app.engine.user_drawn_layout_builder import UserDrawnLayoutBuilder
from backend.tests.layout_examples import assembler, assert_valid_network, locations_from_metres

CABLE = "c"
SQUARE = [[0, 0], [100, 0], [100, 100], [0, 100]]  # four houses at the corners of a 100 m square


def build(first, second, houses=SQUARE):
	# builds the network for a list of drawn cables
	return UserDrawnLayoutBuilder(assembler(), first, second).build(
		locations_from_metres(houses), CABLE
	)


def test_a_drawn_chain_of_n_minus_one_cables_is_used_exactly():
	network = build([0, 1, 2], [1, 2, 3])

	assert_valid_network(network, 4)
	assert network.is_exact
	assert np.allclose(network.segments.lengths_metres(), 100.0)


def test_a_drawn_loop_keeps_the_shortest_cables_and_pays_for_the_spare():
	network = build([0, 1, 2, 3], [1, 2, 3, 0])

	assert_valid_network(network, 4)
	assert not network.is_exact
	assert np.isclose(network.capital_cost_rand(), network.segments.capital_cost_rand() * 4 / 3)


def test_the_longest_cable_of_a_loop_is_the_one_left_unused():
	houses = [[0, 0], [100, 0], [100, 100], [0, 400]]
	network = build([0, 1, 2, 3], [1, 2, 3, 0], houses)

	assert sorted(network.segments.lengths_metres().round().tolist()) == [100.0, 100.0, 316.0]


def test_a_cable_drawn_twice_is_counted_once():
	network = build([0, 1, 2, 1], [1, 2, 3, 0])

	assert network.is_exact


def test_a_gap_in_the_drawing_is_a_plain_error():
	with pytest.raises(ValueError, match="do not join every house"):
		build([0, 2], [1, 3])


@pytest.mark.parametrize(
	("first", "second", "message"),
	[
		([0, 1, 2], [1, 2, 9], "not one of"),
		([0, 1, 2], [1, 2, 4], "not one of"),
		([0, 1, -1], [1, 2, 3], "not one of"),
		([0, 1, 2], [1, 1, 3], "to itself"),
	],
)
def test_bad_house_numbers_are_named_in_the_error(first, second, message):
	with pytest.raises(ValueError, match=message):
		build(first, second)
