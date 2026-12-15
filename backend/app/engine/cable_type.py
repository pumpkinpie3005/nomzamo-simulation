"""One kind of cable: its electrical limits, its price, and the physics of a run of it (D3)."""

import numpy as np


class CableType:
	"""A material and cross-section. Works out resistance, loss, drop and cost for any length."""

	def __init__(
		self,
		name,
		material,
		area_square_millimetres,
		resistivity_ohm_square_mm_per_metre,
		max_current_amps,
		cost_rand_per_metre,
		resistance_factor,
	):
		# every number must be above zero (cost may be zero) or the maths below would divide by zero
		if min(area_square_millimetres, resistivity_ohm_square_mm_per_metre) <= 0:
			raise ValueError("A cable needs a cross-section and a resistivity above zero.")

		if max_current_amps <= 0 or resistance_factor <= 0:
			raise ValueError("A cable needs a current limit and a resistance factor above zero.")

		if cost_rand_per_metre < 0:
			raise ValueError("A cable cannot cost less than zero.")

		self.name = name
		self.material = material
		self.area_square_millimetres = area_square_millimetres
		self.max_current_amps = max_current_amps
		self.cost_rand_per_metre = cost_rand_per_metre
		self._resistance_per_metre = (
			resistance_factor * resistivity_ohm_square_mm_per_metre / area_square_millimetres
		)

		return

	def resistance_ohms_per_metre(self):
		# one conductor, including the warm factor

		return self._resistance_per_metre

	def loop_resistance_ohms(self, length_metres):
		# current goes out along one conductor and back along the other, so twice the length
		return 2.0 * np.asarray(length_metres, dtype=float) * self._resistance_per_metre

	def voltage_drop_volts(self, current_amps, length_metres):
		# the size of the drop from one end to the other; the sign of the current does not matter
		return np.abs(current_amps) * self.loop_resistance_ohms(length_metres)

	def loss_watts(self, current_amps, length_metres):
		# power turned into heat in the cable: current squared times loop resistance
		return np.square(current_amps) * self.loop_resistance_ohms(length_metres)

	def cost_rand(self, length_metres):
		# purchase cost of a run of this cable
		return self.cost_rand_per_metre * np.asarray(length_metres, dtype=float)
