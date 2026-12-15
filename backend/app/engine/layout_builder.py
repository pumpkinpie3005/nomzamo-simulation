"""The interface every layout builder follows. Each only decides which cable links to lay (D2)."""

from abc import ABC, abstractmethod

import numpy as np

from backend.app import defaults


class LayoutBuilder(ABC):
	"""A builder is given house positions and a cable name and returns a rooted NetworkTopology."""

	def __init__(self, assembler):
		# the assembler turns links into a network, so no builder repeats that work
		self._assembler = assembler

		return

	@abstractmethod
	def build(self, locations, cable_name=defaults.DEFAULT_LAYOUT_CABLE_NAME):
		# returns a NetworkTopology; the houses are its first nodes, in file order

		raise NotImplementedError

	@staticmethod
	def require_houses(locations, minimum):
		# a chain or tree of one house has no cable, which the model cannot price
		if locations.count < minimum:
			raise ValueError(f"This layout needs at least {minimum} houses.")

		return

	@staticmethod
	def house_nearest_centre(positions):
		# the village centre is the origin of the flat map, so this keeps paths to the root short

		return int(np.argmin(np.hypot(positions[:, 0], positions[:, 1])))
