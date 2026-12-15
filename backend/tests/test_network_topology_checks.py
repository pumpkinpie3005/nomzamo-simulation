"""Checks approximation labels, counts, bad layouts and large networks for NetworkTopology."""

import numpy as np
import pytest

from backend.app.engine.cable_segment_set import CableSegmentSet
from backend.app.engine.network_topology import NetworkTopology
from backend.tests.network_examples import CATALOGUE, CHAIN, STAR, TREE, topology


def test_a_ring_flattened_to_a_tree_says_it_is_an_approximation():
	exact = topology(CHAIN, house_count=4)
	approximate = topology(CHAIN, house_count=4, note="Ring solved as its lowest-resistance tree.")

	assert exact.is_exact and exact.approximation_note is None
	assert not approximate.is_exact and "Ring" in approximate.approximation_note


def test_the_counts_split_houses_from_junctions():
	star = topology(STAR, house_count=3)

	assert (star.node_count, star.house_count, star.segment_count) == (4, 3, 3)


@pytest.mark.parametrize(
	"parents, message",
	[
		([-1, -1, 0], "exactly one root"),
		([1, 2, 1], "exactly one root"),
		([-1, 2, 1], "not connected"),
		([-1, 5, 0], "does not exist"),
		([-1, 1, 0], "its own parent"),
	],
)
def test_a_broken_layout_is_refused_in_plain_words(parents, message):
	count = len(parents)
	segments = CableSegmentSet.uniform(CATALOGUE, np.full(count - 1, 10.0), "c")

	with pytest.raises(ValueError, match=message):
		NetworkTopology(np.array(parents), count, segments)


def test_a_segment_count_that_does_not_match_the_nodes_is_refused():
	segments = CableSegmentSet.uniform(CATALOGUE, [10.0], "c")

	with pytest.raises(ValueError, match="one cable segment"):
		NetworkTopology(np.array(CHAIN), 4, segments)


def test_more_houses_than_nodes_is_refused():
	with pytest.raises(ValueError, match="houses"):
		topology(CHAIN, house_count=9)


def test_a_very_deep_chain_and_a_very_wide_star_are_both_handled():
	chain_parents = np.arange(-1, 4999)
	chain = topology(chain_parents, house_count=5000)
	star_parents = np.append(np.full(100_000, 100_000), -1)
	star = topology(star_parents, house_count=100_000)

	assert chain.depths()[-1] == 4999
	assert star.subtree_sums(np.append(np.ones(100_000), 0.0))[-1] == 100_000.0


def test_adding_up_never_changes_the_numbers_that_were_given():
	tree = topology(TREE, house_count=6)
	injections = np.array([0.0, 10.0, 20.0, 5.0, 6.0, 7.0])
	tree.subtree_sums(injections)
	tree.segment_flows(injections)

	assert injections.tolist() == [0.0, 10.0, 20.0, 5.0, 6.0, 7.0]


def test_segment_flows_work_when_the_root_is_not_the_first_node():
	star = topology(STAR, house_count=3)

	assert star.segment_flows(np.array([1.0, 2.0, 3.0, 0.0])).tolist() == [1.0, 2.0, 3.0]


def test_the_capital_cost_counts_every_cable_including_spare_ones_that_carry_no_flow():
	spare = CableSegmentSet.uniform(CATALOGUE, [30.0], "c")
	segments = CableSegmentSet.uniform(CATALOGUE, [10.0, 10.0, 10.0], "c")
	plain = NetworkTopology(np.array(STAR), 3, segments)
	with_spare = NetworkTopology(np.array(STAR), 3, segments, redundant_segments=spare)

	# the test cable costs R18 per metre: 30 m is R540, and the spare 30 m adds R540
	assert plain.capital_cost_rand() == pytest.approx(540.0)
	assert with_spare.capital_cost_rand() == pytest.approx(1080.0)
	assert with_spare.segment_count == 3  # spare cables never count as flow paths
