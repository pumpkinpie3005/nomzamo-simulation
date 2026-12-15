"""Sorts a list of parents into levels from the root, and refuses lists that are not a tree (D1)."""

import numpy as np


class TreeLevels:
	"""Level 0 is the root, level 1 its children, and so on. Built without a loop over nodes."""

	def __init__(self, parent_of_node):
		# parent_of_node[i] is the node that node i hangs from, or -1 for the root
		self._parents = np.array(parent_of_node, dtype=int)
		self._check_parents()
		self._root = int(np.flatnonzero(self._parents < 0)[0])
		self._levels = self._build_levels()
		self._depths = self._depths_from_levels()

		return

	def _check_parents(self):
		# every plain mistake gets its own sentence, so the engineer knows what to fix
		count = self._parents.size
		if count == 0:
			raise ValueError("The network has no nodes.")

		if np.any(self._parents >= count):
			raise ValueError("A node hangs from a node that does not exist.")

		if np.any(self._parents == np.arange(count)):
			raise ValueError("A node cannot be its own parent.")

		if np.count_nonzero(self._parents < 0) != 1:
			raise ValueError("The network needs exactly one root (a node with no parent).")

		return

	def _build_levels(self):
		# each step finds all children of the current level at once, so work is one pass over nodes
		order = np.argsort(self._parents, kind="stable")
		sorted_parents = self._parents[order]
		nodes = np.arange(self._parents.size)
		starts = np.searchsorted(sorted_parents, nodes, side="left")
		ends = np.searchsorted(sorted_parents, nodes, side="right")
		levels = [np.array([self._root])]
		while True:
			children = self._children_of(levels[-1], order, starts, ends)
			if children.size == 0:
				break

			levels.append(children)

		if sum(level.size for level in levels) != self._parents.size:
			raise ValueError("Some nodes are not connected to the root.")

		return levels

	@staticmethod
	def _children_of(frontier, order, starts, ends):
		# gathers the sorted ranges of every frontier node's children without a Python loop
		counts = ends[frontier] - starts[frontier]
		offsets = np.cumsum(counts) - counts
		positions = (
			np.arange(counts.sum())
			- np.repeat(offsets, counts)
			+ np.repeat(starts[frontier], counts)
		)

		return np.sort(order[positions])

	def _depths_from_levels(self):
		# the depth of a node is the number of its level
		depths = np.zeros(self._parents.size, dtype=int)
		for depth, level in enumerate(self._levels):
			depths[level] = depth

		return depths

	@property
	def root(self):
		# the one node with no parent

		return self._root

	@property
	def levels(self):
		# copies, so callers cannot reorder the tree
		return [level.copy() for level in self._levels]

	@property
	def depths(self):
		# a copy, one depth per node

		return self._depths.copy()
