"""Checks the read-only views of the network's shape, on the example tree."""

from backend.tests.network_examples import TREE, topology


def test_parents_and_segments_above_are_given_as_copies():
	network = topology(TREE, 6)

	network.parents[:] = 99
	network.segment_above_node[:] = 99

	assert network.parents.tolist() == TREE
	assert network.segment_above_node.tolist()[network.root] == -1


def test_segments_are_numbered_by_node_with_the_root_left_out():
	network = topology(TREE, 6)
	above = network.segment_above_node

	# five non-root nodes take segments 0 to 4 in node order
	assert sorted(above[above >= 0].tolist()) == [0, 1, 2, 3, 4]


def test_levels_start_with_the_root_and_cover_every_node_once():
	network = topology(TREE, 6)
	levels = network.levels

	assert levels[0].tolist() == [network.root]
	assert sorted(node for level in levels for node in level.tolist()) == list(range(6))
