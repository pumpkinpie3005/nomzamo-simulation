"""Checks the tree shape of a network by hand: a star, a chain and a branching tree (D1)."""

import numpy as np
import pytest

from backend.tests.network_examples import CHAIN, STAR, TREE, topology


def test_a_star_has_the_hub_as_root_and_every_house_one_step_away():
	star = topology(STAR, house_count=3)

	assert star.root == 3
	assert star.depths().tolist() == [1, 1, 1, 0]
	assert star.path_to_root(0).tolist() == [0, 3]


def test_a_chain_walks_back_one_house_at_a_time():
	chain = topology(CHAIN, house_count=4)

	assert chain.root == 0
	assert chain.depths().tolist() == [0, 1, 2, 3]
	assert chain.path_to_root(3).tolist() == [3, 2, 1, 0]


def test_the_segments_on_a_path_are_the_cables_walked_over_in_order():
	chain = topology(CHAIN, house_count=4)

	# segments belong to the non-root nodes in order: segment 0 is node 1's cable, and so on
	assert chain.segments_on_path(3).tolist() == [2, 1, 0]
	assert chain.segments_on_path(0).tolist() == []


def test_the_visit_order_has_every_node_before_its_parent_so_flows_can_be_added_up():
	for parents, houses in [(STAR, 3), (CHAIN, 4), (TREE, 6)]:
		network = topology(parents, houses)
		order = list(network.nodes_in_visit_order())
		position = {node: place for place, node in enumerate(order)}

		assert sorted(order) == [node for node in range(len(parents)) if parents[node] >= 0]
		assert all(
			position[node] < position[parents[node]] for node in order if parents[node] in position
		)


def test_the_segments_in_visit_order_follow_the_nodes_in_visit_order():
	chain = topology(CHAIN, house_count=4)

	assert chain.segments_in_visit_order().tolist() == [2, 1, 0]


def test_subtree_sums_add_up_everything_downstream_of_each_node():
	tree = topology(TREE, house_count=6)
	injections = np.array([0.0, 10.0, 20.0, 5.0, 6.0, 7.0])

	assert tree.subtree_sums(injections).tolist() == [48.0, 21.0, 27.0, 5.0, 6.0, 7.0]


def test_segment_flows_are_the_subtree_sums_of_the_nodes_below_each_segment():
	tree = topology(TREE, house_count=6)
	injections = np.array([0.0, 10.0, 20.0, 5.0, 6.0, 7.0])

	# positive means power flowing towards the root; segments follow the non-root nodes in order
	assert tree.segment_flows(injections).tolist() == [21.0, 27.0, 5.0, 6.0, 7.0]


def test_a_house_that_draws_power_gives_a_negative_flow_towards_the_root():
	chain = topology(CHAIN, house_count=4)
	injections = np.array([0.0, 0.0, 0.0, -4.0])

	assert chain.segment_flows(injections).tolist() == [-4.0, -4.0, -4.0]


def test_many_hours_are_added_up_together_along_the_last_axis():
	tree = topology(TREE, house_count=6)
	hours = np.array([[0.0, 10.0, 20.0, 5.0, 6.0, 7.0], [0.0, 1.0, 1.0, 1.0, 1.0, 1.0]])

	assert tree.segment_flows(hours).tolist() == [
		[21.0, 27.0, 5.0, 6.0, 7.0],
		[3.0, 2.0, 1.0, 1.0, 1.0],
	]


def test_the_power_at_the_root_equals_the_sum_of_every_injection():
	tree = topology(TREE, house_count=6)
	injections = np.array([3.0, 10.0, 20.0, 5.0, 6.0, 7.0])

	assert tree.subtree_sums(injections)[0] == pytest.approx(injections.sum())
