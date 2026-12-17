"""The typical house of each cohort that has houses: its demand, its sun and how many houses it stands for (D13)."""

import numpy as np


class CohortProfiles:
	"""Hourly mean demand and sun per house for each populated cohort, ready for the sizing programme."""

	def __init__(self, names, house_counts, demand_watt_hours, solar_factors):
		# demand and solar are (hours, cohorts); a cohort that rounded to no houses is left out by the caller
		self._names = tuple(names)
		self._house_counts = np.array(house_counts, dtype=int)
		self._demand = np.asarray(demand_watt_hours, dtype=float)
		self._solar = np.asarray(solar_factors, dtype=float)
		self._check()

		return

	def _check(self):
		# one column per cohort in every array, and every cohort has at least one house
		cohorts = len(self._names)
		if self._demand.shape[1:] != (cohorts,) or self._solar.shape != self._demand.shape:
			raise ValueError(
				"Demand and sun must be (hours, cohorts), one column per named cohort."
			)

		if self._house_counts.shape != (cohorts,) or np.any(self._house_counts < 1):
			raise ValueError("Every cohort needs a house count of at least one.")

		return

	@property
	def names(self):
		# cohort names in column order

		return self._names

	@property
	def house_counts(self):
		# houses behind each column; a copy

		return self._house_counts.copy()

	@property
	def demand_watt_hours(self):
		# mean demand of one house of each cohort, (hours, cohorts); a copy

		return self._demand.copy()

	@property
	def solar_factors(self):
		# mean output per watt of panel for each cohort, (hours, cohorts); a copy

		return self._solar.copy()

	def index_of(self, name):
		# the column of a cohort, with the real names listed when the name is wrong
		if name not in self._names:
			raise ValueError(f"Unknown cohort {name}. Choose one of: {', '.join(self._names)}.")

		return self._names.index(name)
