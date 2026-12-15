"""Small example networks shared by the topology tests. All made up."""

import numpy as np

from backend.app.engine.cable_catalogue import CableCatalogue
from backend.app.engine.cable_segment_set import CableSegmentSet
from backend.app.engine.cable_type import CableType
from backend.app.engine.network_topology import NetworkTopology

CATALOGUE = CableCatalogue([CableType("c", "copper", 2.5, 0.0172, 22.0, 18.0, 1.0)])


def topology(parents, house_count, note=None):
	# one 10 m segment for every node except the root
	parents = np.array(parents)
	segments = CableSegmentSet.uniform(CATALOGUE, np.full(int((parents >= 0).sum()), 10.0), "c")

	return NetworkTopology(parents, house_count, segments, approximation_note=note)


# star: houses 0, 1, 2 hang straight off a hub (node 3) that is not a house
STAR = [3, 3, 3, -1]
# chain: house 0 is the root, then 1, 2, 3 in a line
CHAIN = [-1, 0, 1, 2]
# tree: 0 is the root; 1 and 2 hang off 0; 3 and 4 off 1; 5 off 2
TREE = [-1, 0, 0, 1, 1, 2]
