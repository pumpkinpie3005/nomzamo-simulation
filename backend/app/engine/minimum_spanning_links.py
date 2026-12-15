"""Finds the shortest set of links that joins every point: the minimum spanning tree (D2)."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import minimum_spanning_tree
from scipy.spatial import Delaunay, QhullError, cKDTree

TINY_DISTANCE_METRES = (
	1e-6  # CONVENTION: stops two houses at one spot looking like "no link" to scipy
)


class MinimumSpanningLinks:
	"""The shortest tree always lies inside the Delaunay triangulation, so only those links are tried."""

	def links(self, positions):
		# returns two arrays: one end and the other end of each of the N - 1 links
		first, second = self._candidate_links(positions)
		distances = np.maximum(
			np.linalg.norm(positions[first] - positions[second], axis=1), TINY_DISTANCE_METRES
		)
		size = len(positions)
		graph = coo_matrix((distances, (first, second)), shape=(size, size)).tocsr()
		tree = minimum_spanning_tree(graph).tocoo()

		return tree.row, tree.col

	def _candidate_links(self, positions):
		# few points or points on one line cannot be triangulated, so they are joined directly
		count = len(positions)
		if count <= 3:
			return self._all_pairs(count)

		try:
			triangles = Delaunay(positions).simplices
		except QhullError:
			return self._along_line(positions)

		pairs = np.vstack([triangles[:, [0, 1]], triangles[:, [1, 2]], triangles[:, [0, 2]]])
		unique = np.unique(np.sort(pairs, axis=1), axis=0)
		first, second = self._join_forgotten_points(positions, unique[:, 0], unique[:, 1])

		return first, second

	@staticmethod
	def _join_forgotten_points(positions, first, second):
		# a point sitting exactly on top of another is left out of the triangulation, so link it
		# to its nearest neighbour by hand
		used = np.zeros(len(positions), dtype=bool)
		used[first] = True
		used[second] = True
		forgotten = np.flatnonzero(~used)
		if forgotten.size == 0:
			return first, second

		_, neighbours = cKDTree(positions).query(positions[forgotten], k=2)
		partner = np.where(neighbours[:, 0] == forgotten, neighbours[:, 1], neighbours[:, 0])

		return np.concatenate([first, forgotten]), np.concatenate([second, partner])

	@staticmethod
	def _all_pairs(count):
		# every pair of a handful of points
		rows, columns = np.triu_indices(count, k=1)

		return rows, columns

	@staticmethod
	def _along_line(positions):
		# points on one line: the shortest tree joins neighbours along it
		centred = positions - positions.mean(axis=0)
		direction = np.linalg.svd(centred, full_matrices=False)[2][0]
		order = np.argsort(centred @ direction, kind="stable")

		return order[:-1], order[1:]
