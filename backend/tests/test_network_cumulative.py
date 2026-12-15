"""Checks adding values down a network from the root, worked by hand on the example networks."""

import numpy as np

from backend.tests.network_examples import CHAIN, STAR, TREE, topology


def test_a_chain_adds_up_segment_values_along_the_line():
	network = topology(CHAIN, 4)

	# the segments belong to nodes 1, 2 and 3, in that order
	assert network.cumulative_from_root([1.0, 10.0, 100.0]).tolist() == [0.0, 1.0, 11.0, 111.0]


def test_a_star_gives_each_house_only_its_own_cable():
	network = topology(STAR, 3)

	# segments belong to nodes 0, 1 and 2; the hub (node 3) is the root
	assert network.cumulative_from_root([5.0, 6.0, 7.0]).tolist() == [5.0, 6.0, 7.0, 0.0]


def test_a_branching_tree_adds_along_each_branch_only():
	network = topology(TREE, 6)
	values = [1.0, 2.0, 10.0, 20.0, 100.0]  # segments of nodes 1, 2, 3, 4, 5

	assert network.cumulative_from_root(values).tolist() == [0.0, 1.0, 2.0, 11.0, 21.0, 102.0]


def test_every_hour_is_done_in_one_call_and_matches_one_hour_at_a_time():
	network = topology(TREE, 6)
	hours = np.arange(15, dtype=float).reshape(3, 5)

	together = network.cumulative_from_root(hours)

	assert together.shape == (3, 6)
	for hour in range(3):
		assert np.allclose(together[hour], network.cumulative_from_root(hours[hour]))


def test_it_undoes_what_the_path_to_root_adds_up():
	network = topology(TREE, 6)
	values = np.array([3.0, 5.0, 7.0, 11.0, 13.0])
	along_path = [values[network.segments_on_path(node)].sum() for node in range(6)]

	assert np.allclose(network.cumulative_from_root(values), along_path)
