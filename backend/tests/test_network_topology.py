"""Checks the tree shape of a network by hand: a star, a chain and a branching tree (D1)."""

import numpy as np
import pytest

from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_segment_set import CableSegmentSet
from backend.app.engine.cable_type import CableType
from backend.app.engine.network_topology import NetworkTopology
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


def test_laying_one_cable_everywhere_changes_cost_and_resistance_but_not_the_shape():
	# the 'c' cable costs 18 R per metre, so five 10 m segments cost 900 R; the thicker cable costs 28 R per metre
	catalogue = CableCatalogue(
		[
			CableType("thin", "copper", 2.5, 0.0172, 22.0, 18.0, 1.0),
			CableType("thick", "copper", 4.0, 0.0172, 30.0, 28.0, 1.0),
		]
	)
	segments = CableSegmentSet.uniform(catalogue, [10.0] * 5, "thin")
	network = NetworkTopology([-1, 0, 0, 1, 1, 2], 6, segments, approximation_note="flattened")
	thicker = network.with_uniform_cable("thick")

	assert network.capital_cost_rand() == pytest.approx(900.0)
	assert thicker.capital_cost_rand() == pytest.approx(1400.0)
	assert thicker.parents.tolist() == network.parents.tolist()
	assert thicker.approximation_note == "flattened"


def test_spare_cables_of_a_flattened_ring_are_re_laid_and_paid_for_too():
	# a 3-node chain of 10 m cables (2 x 10 m) plus one 10 m spare: 3 x 10 m at 18 R is 540 R, at 28 R is 840 R
	catalogue = CableCatalogue(
		[
			CableType("thin", "copper", 2.5, 0.0172, 22.0, 18.0, 1.0),
			CableType("thick", "copper", 4.0, 0.0172, 30.0, 28.0, 1.0),
		]
	)
	tree = CableSegmentSet.uniform(catalogue, [10.0, 10.0], "thin")
	spare = CableSegmentSet.uniform(catalogue, [10.0], "thin")
	ring = NetworkTopology([-1, 0, 1], 3, tree, "ring", redundant_segments=spare)

	assert ring.capital_cost_rand() == pytest.approx(540.0)
	assert ring.with_uniform_cable("thick").capital_cost_rand() == pytest.approx(840.0)


def test_a_different_catalogue_can_be_used_when_re_laying():
	# the engineer's own list has a cable the network was not built with, at 40 R per metre: 5 x 10 m is 2000 R
	own = CableCatalogue([CableType("own", "copper", 6.0, 0.0172, 38.0, 40.0, 1.0)])
	network = topology(TREE, house_count=6)

	assert network.with_uniform_cable("own", own).capital_cost_rand() == pytest.approx(2000.0)
