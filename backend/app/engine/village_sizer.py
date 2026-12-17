"""Sizes the equipment of a whole village, once per cohort or once per house, as the user chooses (E2)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.sizing_mode import SizingMode
from backend.app.engine.village_sizing import VillageSizing


class VillageSizer:
	"""A thin coordinator: it decides which houses are sized together and hands each group to the optimiser."""

	def __init__(self, optimiser, mode=SizingMode.COHORT):
		# the optimiser does the sizing of one house; the mode says which houses count as one
		self._optimiser = optimiser
		self._mode = SizingMode(mode)

		return

	def size(
		self,
		demand_watt_hours,
		solar_factors,
		cohort_ids,
		allowed_unmet_fraction=defaults.ALLOWED_UNMET_DEMAND_FRACTION,
	):
		# demand and solar are (hours, houses); cohort_ids has one label per house
		demand = np.asarray(demand_watt_hours, dtype=float)
		solar = np.asarray(solar_factors, dtype=float)
		cohorts = np.asarray(cohort_ids)
		if demand.ndim != 2 or demand.shape != solar.shape or cohorts.shape != (demand.shape[1],):
			raise ValueError(
				"Give demand and solar as (hours, houses) and one cohort label per house."
			)

		groups = self._groups(cohorts)
		panel_watts = np.zeros(demand.shape[1])
		battery_watt_hours = np.zeros(demand.shape[1])
		annual_cost = np.zeros(demand.shape[1])
		for houses in groups:
			result = self._size_group(demand[:, houses], solar[:, houses], allowed_unmet_fraction)
			panel_watts[houses] = result.panel_watts
			battery_watt_hours[houses] = result.battery_watt_hours
			annual_cost[houses] = result.annual_cost_rand

		return VillageSizing(panel_watts, battery_watt_hours, annual_cost)

	def _groups(self, cohorts):
		# lists of house positions that are sized together: whole cohorts, or one house each
		if self._mode is SizingMode.HOUSE:
			return [[house] for house in range(cohorts.size)]

		return [np.flatnonzero(cohorts == label) for label in np.unique(cohorts)]

	def _size_group(self, demand, solar, allowed_unmet_fraction):
		# a group is sized as one typical house, with the average demand and sun of its members
		typical_demand = demand.mean(axis=1)
		typical_solar = solar.mean(axis=1)

		return self._optimiser.optimise(typical_demand, typical_solar, allowed_unmet_fraction)
