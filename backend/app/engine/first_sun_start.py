"""Starts a run at the first hour with sunshine, so the first day is not spoilt by an arbitrary night (C2)."""

import numpy as np

from backend.app import defaults


class FirstSunStart:
	"""Finds the first sunny hour in the village and cuts everything before it."""

	def __init__(self, sunny_above=defaults.FIRST_SUN_FACTOR):
		# an hour is sunny if any house has a solar factor above this
		self._sunny_above = sunny_above

		return

	def first_hour(self, solar_factors):
		# the row of the first sunny hour; a run with no sun at all cannot be started this way
		solar = np.asarray(solar_factors, dtype=float)
		sunny_hours = np.flatnonzero((solar > self._sunny_above).any(axis=1))
		if sunny_hours.size == 0:
			raise ValueError(
				"There is no sunny hour in these solar factors, so the run cannot start at the first sun."
			)

		return int(sunny_hours[0])

	def trimmed(self, demand_watt_hours, solar_factors):
		# both arrays lose the same leading hours; the number cut is returned so dates can be shifted
		first = self.first_hour(solar_factors)

		return np.asarray(demand_watt_hours)[first:], np.asarray(solar_factors)[first:], first
