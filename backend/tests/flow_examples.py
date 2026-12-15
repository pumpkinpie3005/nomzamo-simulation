"""Small made-up networks for the flow solver tests."""

import numpy as np

from backend.app.engine.cable_segment_set import CableSegmentSet
from backend.app.engine.network_topology import NetworkTopology
from backend.tests.network_examples import CATALOGUE


def network_with_lengths(parents, lengths_metres, house_count=None):
	# a network whose segment lengths are chosen, so the resistance of each is known
	parents = np.array(parents)
	segments = CableSegmentSet.uniform(CATALOGUE, np.array(lengths_metres, dtype=float), "c")

	return NetworkTopology(parents, house_count or len(parents), segments)


def random_network(node_count, seed):
	# each node hangs from an earlier one, so any shape of tree can appear; node 0 is the root
	generator = np.random.default_rng(seed)
	parents = [-1] + [int(generator.integers(0, node)) for node in range(1, node_count)]
	lengths = generator.uniform(5.0, 50.0, node_count - 1)

	return network_with_lengths(parents, lengths)


def random_power(network, hours, seed, size_watts=20.0):
	# some houses draw and some inject, in every hour
	generator = np.random.default_rng(seed)

	return generator.uniform(-size_watts, size_watts, (hours, network.node_count))
