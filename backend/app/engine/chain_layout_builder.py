"""Layout: one cable running along the village, each house tapped in turn (D2)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.layout_builder import LayoutBuilder


class ChainLayoutBuilder(LayoutBuilder):
	"""Houses are joined in order along the village's longest direction."""

	def build(self, locations, cable_name=defaults.DEFAULT_LAYOUT_CABLE_NAME):
		# the longest direction is found from the spread of the positions, with no loop over houses
		self.require_houses(locations, 2)
		positions = locations.positions_metres()
		order = np.argsort(positions @ self.main_direction(positions), kind="stable")
		root = self.house_nearest_centre(positions)

		return self._assembler.assemble(
			order[:-1], order[1:], positions, root, locations.count, cable_name
		)

	@staticmethod
	def main_direction(positions):
		# the eigenvector of the 2 by 2 covariance matrix with the largest eigenvalue
		spread = np.cov(positions.T) if len(positions) > 1 else np.eye(2)
		values, vectors = np.linalg.eigh(np.atleast_2d(spread))

		return vectors[:, np.argmax(values)]
