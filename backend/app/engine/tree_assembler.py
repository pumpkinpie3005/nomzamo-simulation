"""Turns a list of cable links between points into a rooted NetworkTopology (assumption D1a)."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order

from backend.app import defaults
from backend.app.engine.cable_segment_set import CableSegmentSet
from backend.app.engine.network_topology import NetworkTopology


class TreeAssembler:
	"""Shared by every layout builder, so each only has to decide which links to lay."""

	def __init__(self, catalogue, route_factor):
		# a cable cannot be shorter than the straight line, so a factor below 1 is a mistake
		if route_factor < 1.0:
			raise ValueError(
				"The route factor must be at least 1 (a cable is never shorter than a straight line)."
			)

		self._catalogue = catalogue
		self._route_factor = route_factor

		return

	def assemble(
		self, first_nodes, second_nodes, positions, root, house_count, cable_name, **topology_extras
	):
		# links are undirected; the root decides which end of each link is the parent
		node_count = len(positions)
		self._check(first_nodes, node_count, root)
		parents = self._parents(first_nodes, second_nodes, node_count, root)
		children = np.flatnonzero(parents >= 0)
		lengths = self._cable_lengths(children, parents[children], positions)
		segments = CableSegmentSet.uniform(self._catalogue, lengths, cable_name)

		return NetworkTopology(parents, house_count, segments, **topology_extras)

	def spare_cables(self, first_nodes, second_nodes, positions, cable_name):
		# cables laid but carrying no flow (a ring's open link), priced like any other cable
		lengths = self._cable_lengths(first_nodes, second_nodes, positions)

		return CableSegmentSet.uniform(self._catalogue, lengths, cable_name)

	def _cable_lengths(self, first_nodes, second_nodes, positions):
		# straight line between the ends, stretched by the route factor, never below the minimum
		straight = np.linalg.norm(positions[first_nodes] - positions[second_nodes], axis=1)

		return np.maximum(straight * self._route_factor, defaults.MIN_CABLE_LENGTH_METRES)

	@staticmethod
	def _check(first_nodes, node_count, root):
		# a tree over N nodes has exactly N - 1 links, and the root must be one of the nodes
		if not 0 <= root < node_count:
			raise ValueError("The root is not one of the nodes.")

		if len(first_nodes) != node_count - 1:
			raise ValueError(
				f"A network of {node_count} nodes needs one link fewer than it has nodes, so {node_count - 1} links."
			)

		return

	@staticmethod
	def _parents(first_nodes, second_nodes, node_count, root):
		# a breadth-first walk from the root gives each node's parent in one pass
		ones = np.ones(len(first_nodes))
		links = coo_matrix((ones, (first_nodes, second_nodes)), shape=(node_count, node_count))
		order, predecessors = breadth_first_order(
			links.tocsr(), root, directed=False, return_predecessors=True
		)
		if order.size != node_count:
			raise ValueError("Some nodes are not connected to the others by any cable.")

		predecessors = predecessors.astype(int)
		predecessors[root] = -1

		return predecessors
