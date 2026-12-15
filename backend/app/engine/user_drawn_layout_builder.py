"""Layout: the cables the user drew on the map, as pairs of house numbers (D2)."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import minimum_spanning_tree

from backend.app import defaults
from backend.app.engine.layout_builder import LayoutBuilder


class UserDrawnLayoutBuilder(LayoutBuilder):
	"""Extra cables that would make a loop are kept as paid-for spares, and the flows become approximate (D1)."""

	def __init__(self, assembler, first_houses, second_houses):
		# house numbers count from 0 in file order, the same as everywhere else
		super().__init__(assembler)
		self._first_houses = np.asarray(first_houses, dtype=int)
		self._second_houses = np.asarray(second_houses, dtype=int)

		return

	def build(self, locations, cable_name=defaults.DEFAULT_LAYOUT_CABLE_NAME):
		# the shortest drawn cables that join everyone carry the flow; the rest are spares
		self.require_houses(locations, 2)
		positions = locations.positions_metres()
		first, second = self._clean_links(locations.count)
		kept = self._spanning_subset(positions, first, second, locations.count)
		root = self.house_nearest_centre(positions)
		extras = {}
		if not kept.all():
			extras = self._extras(positions, first[~kept], second[~kept], cable_name)

		return self._assembler.assemble(
			first[kept], second[kept], positions, root, locations.count, cable_name, **extras
		)

	def _clean_links(self, house_count):
		# each drawn cable is stored smaller-number-first, once, so a cable drawn twice is not paid twice
		ends = np.column_stack([self._first_houses, self._second_houses])
		if ends.size and (ends.min() < 0 or ends.max() >= house_count):
			raise ValueError(
				f"A drawn cable names a house that is not one of the {house_count} houses."
			)

		if (ends[:, 0] == ends[:, 1]).any():
			raise ValueError("A drawn cable joins a house to itself.")

		unique = np.unique(np.sort(ends, axis=1), axis=0)

		return unique[:, 0], unique[:, 1]

	def _spanning_subset(self, positions, first, second, house_count):
		# Kruskal's minimum spanning tree over the drawn cables only; fewer than N - 1 edges means a gap
		lengths = np.maximum(np.linalg.norm(positions[first] - positions[second], axis=1), 1e-6)
		graph = coo_matrix((lengths, (first, second)), shape=(house_count, house_count)).tocsr()
		tree = minimum_spanning_tree(graph).tocoo()
		if tree.nnz != house_count - 1:
			raise ValueError("The drawn cables do not join every house into one network.")

		keys = first * house_count + second
		tree_keys = np.minimum(tree.row, tree.col) * house_count + np.maximum(tree.row, tree.col)

		return np.isin(keys, tree_keys)

	def _extras(self, positions, spare_first, spare_second, cable_name):
		# the spare cables are priced, and the note tells the engineer why flows are approximate
		spare = self._assembler.spare_cables(spare_first, spare_second, positions, cable_name)
		note = (
			f"{spare_first.size} drawn cable(s) would make a loop, so they carry no flow here (D1)."
		)

		return {"redundant_segments": spare, "approximation_note": note}
