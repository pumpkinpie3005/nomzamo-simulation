"""Checks the cluster layout: a tree inside each cluster, and the clusters bridged together."""

import numpy as np
import pytest

from backend.app.engine.cluster_layout_builder import ClusterLayoutBuilder
from backend.tests.layout_examples import (
	assembler,
	assert_valid_network,
	locations_from_metres,
	random_village,
)

CABLE = "c"
# two streets of three houses, 1000 m apart, houses 10 m apart along each street
TWO_STREETS = [[0, 0], [10, 0], [20, 0], [1000, 0], [1010, 0], [1020, 0]]
STREET_LABELS = ["west", "west", "west", "east", "east", "east"]


def test_two_streets_get_two_short_trees_and_one_long_bridge():
	builder = ClusterLayoutBuilder(assembler(), STREET_LABELS)
	network = builder.build(locations_from_metres(TWO_STREETS), CABLE)
	lengths = sorted(network.segments.lengths_metres().round().tolist())

	assert_valid_network(network, 6)
	assert lengths == [10.0, 10.0, 10.0, 10.0, 1000.0]


def test_the_bridge_joins_the_middle_house_of_each_street():
	builder = ClusterLayoutBuilder(assembler(), STREET_LABELS)
	network = builder.build(locations_from_metres(TWO_STREETS), CABLE)

	# root is house 2; houses 1 and 4 are the street middles, so the bridge runs 1 to 4
	assert network.depths().tolist() == [2, 1, 0, 3, 2, 3]


def test_one_cluster_is_just_a_tree_and_a_single_house_cluster_needs_no_cable():
	village = random_village(30)
	one = ClusterLayoutBuilder(assembler(), ["all"] * 30).build(village, CABLE)
	singles = ClusterLayoutBuilder(assembler(), list(range(30))).build(village, CABLE)

	assert_valid_network(one, 30)
	assert_valid_network(singles, 30)


def test_a_label_for_every_house_is_needed():
	builder = ClusterLayoutBuilder(assembler(), ["a", "b"])

	with pytest.raises(ValueError, match="needs one"):
		builder.build(random_village(5), CABLE)


def test_many_houses_in_many_clusters_stay_valid():
	labels = np.arange(20_000) % 50

	network = ClusterLayoutBuilder(assembler(), labels).build(random_village(20_000), CABLE)

	assert_valid_network(network, 20_000)
