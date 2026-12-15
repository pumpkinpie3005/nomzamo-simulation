"""The solar panels of every house, held as arrays so the engine never loops over houses."""

import numpy as np


class PvFleet:
	"""Owns the panel rating of each house and turns sunshine into watts."""

	def __init__(self, rated_peak_watts, system_derating_fraction=1.0):
		# copy the ratings so nothing outside can change them behind the fleet's back
		ratings = np.array(rated_peak_watts, dtype=float)
		if np.any(ratings < 0):
			raise ValueError("Panel rating cannot be negative.")

		# a derating above 1 would make panels produce more than their rating
		if not 0 < system_derating_fraction <= 1:
			raise ValueError("System derating must be between 0 and 1.")

		self._rated_peak_watts = ratings
		self.system_derating_fraction = system_derating_fraction

		return

	@property
	def count(self):
		# number of houses in the fleet

		return self._rated_peak_watts.size

	@property
	def rated_peak_watts(self):
		# a copy, so callers cannot edit the fleet's ratings by accident

		return self._rated_peak_watts.copy()

	def output_for(self, solar_factors):
		# solar_factors is output per watt of panel, shape (houses,) or (hours, houses)
		factors = np.asarray(solar_factors, dtype=float)

		if factors.shape[-1] != self.count:
			raise ValueError("Give one solar factor per house.")

		# a negative factor would mean a panel that draws power
		if np.any(factors < 0):
			raise ValueError("A solar factor cannot be negative.")

		return factors * self._rated_peak_watts * self.system_derating_fraction
