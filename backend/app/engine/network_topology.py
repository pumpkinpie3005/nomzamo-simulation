"""The shape of a network as a tree: who hangs from whom, over which cable (assumptions D1, D2)."""

import numpy as np

from backend.app.engine.tree_levels import TreeLevels


class NetworkTopology:
	"""Nodes 0 to houses-1 are houses; any later nodes are junctions (a hub, a pole). One root.

	Every node except the root has one cable segment to its parent. Segment s belongs to the
	s-th non-root node in node order. Flow is positive when power moves towards the root.
	"""

	def __init__(
		self,
		parent_of_node,
		house_count,
		segments,
		approximation_note=None,
		redundant_segments=None,
	):
		# a ring or mesh is handed in already flattened to a tree, with a note saying so (D1)
		self._levels = TreeLevels(parent_of_node)
		self._parents = np.array(parent_of_node, dtype=int)
		self.house_count = int(house_count)
		self.segments = segments
		self.approximation_note = approximation_note
		self._redundant_segments = redundant_segments  # laid and paid for, but carries no flow
		self._check_sizes()
		self._child_of_segment = np.flatnonzero(self._parents >= 0)
		self._segment_of_node = np.full(self._parents.size, -1, dtype=int)
		self._segment_of_node[self._child_of_segment] = np.arange(self._child_of_segment.size)

		return

	def _check_sizes(self):
		# a segment per non-root node, and no more houses than nodes
		if self.segments.count != self._parents.size - 1:
			raise ValueError(
				"The network needs exactly one cable segment for each node except the root."
			)

		if not 0 <= self.house_count <= self._parents.size:
			raise ValueError("There cannot be more houses than nodes.")

		return

	@property
	def root(self):
		# the node every path ends at

		return self._levels.root

	@property
	def node_count(self):
		# houses plus junctions

		return int(self._parents.size)

	@property
	def segment_count(self):
		# one fewer than the nodes

		return int(self.segments.count)

	@property
	def is_exact(self):
		# false for a ring or mesh that was flattened to a tree

		return self.approximation_note is None

	def capital_cost_rand(self):
		# the tree's cables plus any spare cables of a flattened ring, which are bought all the same
		spare_cost = (
			0.0
			if self._redundant_segments is None
			else self._redundant_segments.capital_cost_rand()
		)

		return self.segments.capital_cost_rand() + spare_cost

	def with_uniform_cable(self, cable_name, catalogue=None):
		# the same layout laid with one cable everywhere, spare cables included; this network is not changed
		spare = self._redundant_segments
		spare_uniform = None if spare is None else spare.with_uniform_cable(cable_name, catalogue)

		return NetworkTopology(
			self._parents,
			self.house_count,
			self.segments.with_uniform_cable(cable_name, catalogue),
			self.approximation_note,
			spare_uniform,
		)

	@property
	def parents(self):
		# the parent of every node, -1 for the root; a copy

		return self._parents.copy()

	@property
	def levels(self):
		# the nodes at each depth, root first; copies

		return self._levels.levels

	@property
	def segment_above_node(self):
		# the index of the segment between each node and its parent, -1 for the root; a copy

		return self._segment_of_node.copy()

	def child_node_of_segment(self):
		# for each segment, the node at its far end from the root; a copy

		return self._child_of_segment.copy()

	def depths(self):
		# steps from the root, one per node; a copy

		return self._levels.depths

	def path_to_root(self, node):
		# the nodes from the given node up to and including the root
		path = [int(node)]
		while self._parents[path[-1]] >= 0:
			path.append(int(self._parents[path[-1]]))

		return np.array(path)

	def segments_on_path(self, node):
		# the segments walked over from the node to the root, nearest the node first
		path = self.path_to_root(node)

		return self._segment_of_node[path[:-1]]

	def nodes_in_visit_order(self):
		# deepest level first, so every node comes before its parent; the root is left out
		deepest_first = self._levels.levels[:0:-1]

		return np.concatenate(deepest_first) if deepest_first else np.array([], dtype=int)

	def segments_in_visit_order(self):
		# the same order, as segment numbers
		return self._segment_of_node[self.nodes_in_visit_order()]

	def subtree_sums(self, values):
		# for each node, its own value plus everything below it; the last axis is the nodes,
		# so a whole table of hours is added up with one pass over the levels
		table = np.array(values, dtype=float)
		by_node = np.moveaxis(table, -1, 0)
		for level in self._levels.levels[:0:-1]:
			np.add.at(by_node, self._parents[level], by_node[level])

		return np.moveaxis(by_node, 0, -1)

	def segment_flows(self, net_injection):
		# power moving over each segment towards the root: everything downstream of the segment
		return self.subtree_sums(net_injection)[..., self._child_of_segment]

	def cumulative_from_root(self, segment_values):
		# for each node, the sum of the values of the segments between it and the root (the root gets 0);
		# the last axis is the segments, and the work is one pass down the levels for every hour at once
		table = np.asarray(segment_values, dtype=float)
		by_segment = np.moveaxis(table, -1, 0)
		totals = np.zeros((self.node_count, *by_segment.shape[1:]))
		for level in self._levels.levels[1:]:
			totals[level] = totals[self._parents[level]] + by_segment[self._segment_of_node[level]]

		return np.moveaxis(totals, 0, -1)
