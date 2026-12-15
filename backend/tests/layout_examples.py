"""Made-up village positions and checks shared by the layout builder tests."""

import numpy as np

from backend.app.engine.house_locations import HouseLocations
from backend.app.engine.tree_assembler import TreeAssembler
from backend.tests.network_examples import CATALOGUE

METRES_PER_DEGREE = 111_195.0  # about 111 km per degree of latitude


def locations_from_metres(east_north_metres):
	# builds HouseLocations around Ermelo from positions given in metres east and north
	points = np.asarray(east_north_metres, dtype=float)
	latitudes = -26.53 + points[:, 1] / METRES_PER_DEGREE
	longitudes = 29.98 + points[:, 0] / (METRES_PER_DEGREE * np.cos(np.radians(26.53)))

	return HouseLocations([f"h{n}" for n in range(len(points))], latitudes, longitudes)


def random_village(house_count, seed=1, width_metres=800.0):
	# houses scattered at random over a square
	generator = np.random.default_rng(seed)

	return locations_from_metres(generator.random((house_count, 2)) * width_metres)


def assembler(route_factor=1.0):
	# route factor 1 keeps cable lengths equal to straight-line distances, so hand checks are easy
	return TreeAssembler(CATALOGUE, route_factor)


def assert_valid_network(network, house_count):
	# every house reaches the root, and the cable list matches the nodes
	assert network.house_count == house_count
	assert network.segment_count == network.node_count - 1
	assert (network.depths() >= 0).all()
	assert network.subtree_sums(np.ones(network.node_count))[network.root] == network.node_count
