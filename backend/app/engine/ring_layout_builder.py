"""Layout: houses joined in a loop around the village (D2, D1)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.layout_builder import LayoutBuilder


class RingLayoutBuilder(LayoutBuilder):
	"""A ring is flattened to a tree, so flows are approximate (D1); the spare cable is still paid for."""

	def build(self, locations, cable_name=defaults.DEFAULT_LAYOUT_CABLE_NAME):
		# the open link is the one furthest round the ring from the root, which keeps both arms short
		self.require_houses(locations, 3)
		positions = locations.positions_metres()
		ring = self._houses_by_angle(positions)
		first, second = ring, np.roll(ring, -1)
		root = self.house_nearest_centre(positions)
		open_link = self._link_opposite_root(positions, first, second, root)
		keep = np.arange(len(ring)) != open_link
		spare = self._assembler.spare_cables(first[~keep], second[~keep], positions, cable_name)
		note = "The ring is solved as a tree: its open link carries no flow (D1)."

		return self._assembler.assemble(
			first[keep],
			second[keep],
			positions,
			root,
			locations.count,
			cable_name,
			redundant_segments=spare,
			approximation_note=note,
		)

	@staticmethod
	def _houses_by_angle(positions):
		# walking round the village centre in angle order gives the shortest loop for a round village
		angles = np.arctan2(positions[:, 1], positions[:, 0])

		return np.argsort(angles, kind="stable")

	@staticmethod
	def _link_opposite_root(positions, first, second, root):
		# arc length is measured along the ring, and the link whose middle lies half a loop away is opened
		link_lengths = np.linalg.norm(positions[first] - positions[second], axis=1)
		ends = np.cumsum(link_lengths)
		middles = ends - link_lengths / 2
		root_arc = middles[np.flatnonzero((first == root) | (second == root))[0]]
		arc_away = np.abs(middles - root_arc)
		distance_round = np.minimum(arc_away, ends[-1] - arc_away)

		return int(np.argmax(distance_round))
