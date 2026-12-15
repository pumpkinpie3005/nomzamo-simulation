"""Checks that a list of cable links becomes a rooted network with the right cable lengths."""

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.tree_assembler import TreeAssembler
from backend.tests.network_examples import CATALOGUE

# four points on a line, 100 m apart: 0 - 1 - 2 - 3
LINE = np.array([[0.0, 0.0], [100.0, 0.0], [200.0, 0.0], [300.0, 0.0]])


def assemble(edges, root=0, route_factor=1.0, positions=LINE, house_count=4):
	first = np.array([edge[0] for edge in edges])
	second = np.array([edge[1] for edge in edges])

	return TreeAssembler(CATALOGUE, route_factor).assemble(
		first, second, positions, root, house_count, "c"
	)


def test_links_become_parents_that_point_towards_the_chosen_root():
	network = assemble([(0, 1), (1, 2), (2, 3)], root=0)

	assert network.root == 0
	assert network.path_to_root(3).tolist() == [3, 2, 1, 0]


def test_a_different_root_turns_the_same_links_around():
	network = assemble([(0, 1), (1, 2), (2, 3)], root=3)

	assert network.path_to_root(0).tolist() == [0, 1, 2, 3]


def test_the_links_may_be_listed_in_either_direction_and_any_order():
	network = assemble([(3, 2), (1, 0), (2, 1)], root=0)

	assert network.path_to_root(3).tolist() == [3, 2, 1, 0]


def test_each_cable_is_as_long_as_the_distance_between_its_ends_times_the_route_factor():
	network = assemble([(0, 1), (1, 2), (2, 3)], route_factor=1.2)

	assert network.segments.lengths_metres().tolist() == pytest.approx([120.0, 120.0, 120.0])


def test_the_cable_names_and_lengths_follow_the_non_root_nodes_in_order():
	positions = np.array([[0.0, 0.0], [100.0, 0.0], [0.0, 50.0]])
	network = assemble([(0, 1), (0, 2)], positions=positions, house_count=3)

	assert network.segments.lengths_metres().tolist() == pytest.approx([100.0, 50.0])


def test_a_hub_junction_that_is_not_a_house_can_be_the_root():
	positions = np.array([[-10.0, 0.0], [10.0, 0.0], [0.0, 0.0]])
	network = assemble([(0, 2), (1, 2)], root=2, positions=positions, house_count=2)

	assert network.root == 2 and network.house_count == 2


def test_links_that_leave_a_node_out_are_refused_as_not_connected():
	with pytest.raises(ValueError, match="not connected"):
		assemble([(0, 1), (0, 1), (2, 3)], root=0)


def test_the_wrong_number_of_links_is_refused_so_a_loop_is_never_hidden():
	with pytest.raises(ValueError, match="one link fewer than"):
		assemble([(0, 1), (1, 2), (2, 3), (3, 0)])


def test_a_root_that_does_not_exist_is_refused():
	with pytest.raises(ValueError, match="root"):
		assemble([(0, 1), (1, 2), (2, 3)], root=9)


def test_a_route_factor_below_one_is_refused_because_a_cable_cannot_be_shorter_than_the_straight_line():
	with pytest.raises(ValueError, match="route factor"):
		TreeAssembler(CATALOGUE, 0.9)


def test_a_house_right_beside_its_junction_still_gets_the_shortest_cable_not_a_zero_length():
	positions = np.array([[0.0, 0.0], [0.0, 0.0], [100.0, 0.0]])
	network = assemble([(0, 1), (1, 2)], positions=positions, house_count=3)

	assert network.segments.lengths_metres().tolist() == [defaults.MIN_CABLE_LENGTH_METRES, 100.0]
