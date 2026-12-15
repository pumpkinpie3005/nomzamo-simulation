"""Layout: a hub in the middle of the village with a cable from every house to it (D2)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.layout_builder import LayoutBuilder


class StarLayoutBuilder(LayoutBuilder):
	"""Simple and robust, but long cables for the houses at the edge."""

	def build(self, locations, cable_name=defaults.DEFAULT_LAYOUT_CABLE_NAME):
		# the hub is one extra node at the village centre, and it is the root
		self.require_houses(locations, 1)
		houses = locations.count
		positions = np.vstack([locations.positions_metres(), [[0.0, 0.0]]])
		first = np.arange(houses)
		second = np.full(houses, houses)

		return self._assembler.assemble(first, second, positions, houses, houses, cable_name)
