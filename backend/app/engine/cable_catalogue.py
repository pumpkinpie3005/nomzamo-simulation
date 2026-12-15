"""The cables an engineer can choose from, as one list with columns of numbers (D3)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.cable_type import CableType


class CableCatalogue:
	"""Keeps cable types in a fixed order, so other classes can refer to a cable by its position."""

	def __init__(self, cable_types):
		# positions matter (a segment says "cable 3"), so the order given is the order kept
		if not cable_types:
			raise ValueError("The catalogue needs at least one cable.")

		names = [cable.name for cable in cable_types]
		repeated = sorted({name for name in names if names.count(name) > 1})
		if repeated:
			raise ValueError(f"The cable name {repeated[0]} appears twice.")

		self._cable_types = tuple(cable_types)
		self.names = tuple(names)
		self._max_current = np.array([cable.max_current_amps for cable in cable_types], dtype=float)
		self._cost = np.array([cable.cost_rand_per_metre for cable in cable_types], dtype=float)
		self._resistance = np.array(
			[cable.resistance_ohms_per_metre() for cable in cable_types], dtype=float
		)

		return

	@classmethod
	def from_defaults(cls):
		# every number comes from defaults.py, so none are fixed in the code

		return cls.from_table(
			defaults.CABLE_TABLE,
			defaults.CABLE_RESISTIVITY_OHM_SQUARE_MM_PER_METRE,
			defaults.CABLE_RESISTANCE_WARM_FACTOR,
		)

	@classmethod
	def from_table(cls, table, resistivity_by_material, resistance_factor):
		# each row is material, cross-section in mm2, safe current in A, cost in R per metre
		cables = []
		for material, area, max_current, cost in table:
			if material not in resistivity_by_material:
				raise ValueError(f"There is no resistivity for the material {material}.")

			name = f"{material} {area:g} mm2"
			resistivity = resistivity_by_material[material]
			cables.append(
				CableType(name, material, area, resistivity, max_current, cost, resistance_factor)
			)

		return cls(cables)

	@property
	def materials(self):
		# each material once, in the order it first appears

		return tuple(dict.fromkeys(cable.material for cable in self._cable_types))

	def index_of(self, name):
		# the position of a cable, with the real choices listed when the name is wrong
		if name not in self.names:
			raise ValueError(f"Unknown cable {name}. Choose one of: {', '.join(self.names)}.")

		return self.names.index(name)

	def type_at(self, index):
		# the cable at a position

		return self._cable_types[index]

	def max_current_amps(self):
		# safe current of every cable, in catalogue order; a copy

		return self._max_current.copy()

	def cost_rand_per_metre(self):
		# price of every cable, in catalogue order; a copy

		return self._cost.copy()

	def resistance_ohms_per_metre(self):
		# one-conductor resistance of every cable, in catalogue order; a copy

		return self._resistance.copy()

	def cheapest_first(self):
		# positions sorted by price per metre, which is the order the size selector tries them in

		return np.argsort(self._cost, kind="stable")
