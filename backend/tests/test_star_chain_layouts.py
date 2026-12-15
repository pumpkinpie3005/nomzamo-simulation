"""Checks the star and chain builders on small villages worked out by hand."""

import numpy as np
import pytest

from backend.app.engine.chain_layout_builder import ChainLayoutBuilder
from backend.app.engine.star_layout_builder import StarLayoutBuilder
from backend.tests.layout_examples import (
	assembler,
	assert_valid_network,
	locations_from_metres,
	random_village,
)

# five houses on an east-west line, 100 m apart
LINE = locations_from_metres([[-200.0, 0.0], [-100.0, 0.0], [0.0, 0.0], [100.0, 0.0], [200.0, 0.0]])


def test_a_star_has_a_hub_in_the_middle_and_a_cable_from_every_house_to_it():
	network = StarLayoutBuilder(assembler()).build(LINE, "c")

	assert_valid_network(network, 5)
	assert network.node_count == 6 and network.root == 5
	assert sorted(network.segments.lengths_metres().round().tolist()) == [
		1.0,
		100.0,
		100.0,
		200.0,
		200.0,
	]


def test_a_chain_follows_the_houses_along_the_line_even_when_they_are_listed_out_of_order():
	shuffled = locations_from_metres(
		[[100.0, 0.0], [-200.0, 0.0], [200.0, 0.0], [0.0, 0.0], [-100.0, 0.0]]
	)
	network = ChainLayoutBuilder(assembler()).build(shuffled, "c")

	assert_valid_network(network, 5)
	assert network.segments.lengths_metres().round().tolist() == [100.0] * 4
	assert network.depths().max() == 2  # rooted at the middle house, so two steps each way


def test_a_chain_on_a_bent_row_still_orders_the_houses_along_the_row():
	diagonal = locations_from_metres([[x, x] for x in (0.0, 50.0, 100.0, 150.0)])
	network = ChainLayoutBuilder(assembler()).build(diagonal, "c")

	assert network.segments.lengths_metres().round().tolist() == [71.0] * 3


def test_the_root_is_the_house_nearest_the_middle_of_the_village():
	network = ChainLayoutBuilder(assembler()).build(LINE, "c")

	assert network.root == 2


def test_the_cable_name_must_exist_in_the_catalogue():
	with pytest.raises(ValueError, match="Unknown cable"):
		StarLayoutBuilder(assembler()).build(LINE, "gold")


def test_chain_and_star_work_for_many_houses_too():
	village = random_village(5000, seed=4)

	assert_valid_network(StarLayoutBuilder(assembler()).build(village, "c"), 5000)
	assert_valid_network(ChainLayoutBuilder(assembler()).build(village, "c"), 5000)
	assert np.all(ChainLayoutBuilder(assembler()).build(village, "c").segments.lengths_metres() > 0)
