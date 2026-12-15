"""Checks the minimum tree builder against a brute-force best tree and on awkward villages."""

import time

import pytest
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial.distance import pdist, squareform

from backend.app.engine.chain_layout_builder import ChainLayoutBuilder
from backend.app.engine.tree_layout_builder import TreeLayoutBuilder
from backend.tests.layout_examples import (
	assembler,
	assert_valid_network,
	locations_from_metres,
	random_village,
)

# five houses on an east-west line, 100 m apart
LINE = locations_from_metres([[-200.0, 0.0], [-100.0, 0.0], [0.0, 0.0], [100.0, 0.0], [200.0, 0.0]])


def test_the_minimum_tree_is_as_short_as_the_best_possible_tree():
	village = random_village(150, seed=3)
	network = TreeLayoutBuilder(assembler()).build(village, "c")
	positions = village.positions_metres()
	best = minimum_spanning_tree(squareform(pdist(positions))).sum()

	assert_valid_network(network, 150)
	assert network.segments.lengths_metres().sum() == pytest.approx(best, rel=1e-9)


def test_the_minimum_tree_on_a_straight_row_is_the_chain():
	network = TreeLayoutBuilder(assembler()).build(LINE, "c")

	assert network.segments.lengths_metres().round().tolist() == [100.0] * 4


def test_two_houses_make_one_cable_and_one_house_cannot_make_a_chain_or_tree():
	two = locations_from_metres([[0.0, 0.0], [60.0, 0.0]])

	assert TreeLayoutBuilder(assembler()).build(two, "c").segment_count == 1
	one = locations_from_metres([[0.0, 0.0]])
	with pytest.raises(ValueError, match="at least 2 houses"):
		ChainLayoutBuilder(assembler()).build(one, "c")

	with pytest.raises(ValueError, match="at least 2 houses"):
		TreeLayoutBuilder(assembler()).build(one, "c")


def test_a_village_where_every_house_is_in_a_straight_line_is_not_a_problem_for_the_tree():
	line = locations_from_metres([[float(x), float(x) * 2] for x in range(0, 500, 50)])

	assert_valid_network(TreeLayoutBuilder(assembler()).build(line, "c"), 10)


def test_a_hundred_thousand_houses_build_a_tree_quickly():
	village = random_village(100_000, seed=2, width_metres=5000.0)
	started = time.perf_counter()
	network = TreeLayoutBuilder(assembler()).build(village, "c")

	assert_valid_network(network, 100_000)
	assert time.perf_counter() - started < 15.0


def test_two_houses_at_the_same_spot_still_get_joined_by_the_tree():
	village = locations_from_metres(
		[[0.0, 0.0], [0.0, 0.0], [100.0, 0.0], [100.0, 80.0], [0.0, 90.0]]
	)

	assert_valid_network(TreeLayoutBuilder(assembler()).build(village, "c"), 5)
