"""Everything a study reads before it simulates: who lives where, and where demand and sun come from (T27b)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.cohort_profiles import CohortProfiles


class StudyInputs:
	"""Hands out demand and sun a few days at a time, so a big village never holds a whole year at once."""

	HOURS_PER_DAY = 24  # CONVENTION: the time axis is hourly, so a day is 24 steps

	def __init__(
		self,
		settings,
		population,
		locations,
		demand_source,
		solar_source,
		hours_per_chunk=defaults.CHUNK_HOURS,
		time_axis=None,
	):
		# the sources are the interchangeable parts: synthetic or uploaded demand, calculated or PVGIS sun
		self._settings = settings
		self._population = population
		self._locations = locations
		self._demand_source = demand_source
		self._solar_source = solar_source
		self._time_axis = time_axis or settings.time_axis()  # a given axis may start after midnight
		self._days_per_chunk = max(1, int(hours_per_chunk) // self.HOURS_PER_DAY)

		return

	@property
	def settings(self):
		# the study settings these inputs were built from

		return self._settings

	@property
	def population(self):
		# every house, its cohort, panel and battery

		return self._population

	@property
	def locations(self):
		# where the houses are

		return self._locations

	@property
	def time_axis(self):
		# the hours of the run

		return self._time_axis

	@property
	def solar_label(self):
		# says where the sun numbers came from, so reports never pass calculated sun off as measured

		return self._solar_source.label

	def chunks(self):
		# (demand, solar) pairs of whole days in time order, each (hours, houses)
		days = self._time_axis.day_count
		for first in range(0, days, self._days_per_chunk):
			stop = min(first + self._days_per_chunk, days)
			demand = self._demand_source.demand_for_days(
				self._population, self._time_axis, first, stop
			)
			solar = self._solar_source.solar_for_days(
				self._population.count, self._time_axis, first, stop
			)
			yield demand, solar

		return

	def cohort_profiles(self):
		# the mean house of every populated cohort; one pass over the chunks, one small matrix product each
		names = [
			name
			for name in self._population.cohort_names
			if self._population.count_in_cohort(name) > 0
		]
		weights = self._averaging_weights(names)
		parts = [(demand @ weights, solar @ weights) for demand, solar in self.chunks()]
		counts = [self._population.count_in_cohort(name) for name in names]

		return CohortProfiles(
			names,
			counts,
			np.vstack([part[0] for part in parts]),
			np.vstack([part[1] for part in parts]),
		)

	def _averaging_weights(self, names):
		# (houses, cohorts): each column holds one over the cohort's house count for that cohort's houses
		weights = np.zeros((self._population.count, len(names)))
		for column, name in enumerate(names):
			members = self._population.houses_in_cohort(name)
			weights[members, column] = 1.0 / members.size

		return weights
