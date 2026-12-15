"""Synthetic demand with two sliders: how different routines are, and how different load sizes are."""

import numpy as np

from backend.app import defaults
from backend.app.engine.daily_routine_sampler import DailyRoutineSampler
from backend.app.engine.demand_profile_source import DemandProfileSource
from backend.app.engine.routine_library import RoutineLibrary

LOAD_SIZE_STREAM_KEY = 0  # CONVENTION: keeps load sizes separate from the daily routine draws


class SyntheticDiverseDemandSource(DemandProfileSource):
	"""Used when no measured demand has been collected yet (assumption B2)."""

	def __init__(
		self,
		routine_library,
		routine_diversity,
		load_size_diversity,
		seed,
		max_load_size_spread=defaults.MAX_LOAD_SIZE_SPREAD,
	):
		# routine slider is checked by the sampler; the load slider is checked here
		if not 0 <= load_size_diversity <= 1:
			raise ValueError("The load size diversity must be between 0 and 1.")

		self._hourly_watt_hours = routine_library.hourly_watt_hours_matrix()
		self._sampler = DailyRoutineSampler(routine_library, routine_diversity, seed)
		self._load_size_spread = load_size_diversity * max_load_size_spread
		self._seed = seed

		return

	@classmethod
	def from_settings(cls, study_settings, routine_library=None):
		# the sliders and seed live in the study settings; the routines come from the library

		return cls(
			routine_library or RoutineLibrary.from_defaults(),
			study_settings.routine_diversity,
			study_settings.load_size_diversity,
			study_settings.seed,
		)

	def demand_for_days(self, population, time_axis, first_day, stop_day):
		# every hour of the chosen days: routine of that house on that day, times the house's size
		hours = self._hours_in_days(time_axis, first_day, stop_day)
		routine_of_each_day = self._routine_of_each_day(population.count, first_day, stop_day)
		routine_in_each_hour = routine_of_each_day[time_axis.day_index[hours] - first_day]
		energy_at_typical_size = self._hourly_watt_hours[
			routine_in_each_hour, time_axis.hour_of_day[hours][:, None]
		]

		return energy_at_typical_size * self._load_size_factors(population.count)

	@staticmethod
	def _hours_in_days(time_axis, first_day, stop_day):
		# positions on the time axis that fall inside the requested days
		if not 0 <= first_day < stop_day <= time_axis.day_count:
			raise ValueError("Ask for days inside the run, with the first day before the last.")

		return np.flatnonzero((time_axis.day_index >= first_day) & (time_axis.day_index < stop_day))

	def _routine_of_each_day(self, house_count, first_day, stop_day):
		# (days, houses) routine numbers; the loop runs over days, never over houses
		routines = np.empty((stop_day - first_day, house_count), dtype=np.int8)
		for day_number in range(first_day, stop_day):
			routines[day_number - first_day] = self._sampler.sample_day(house_count, day_number)

		return routines

	def _load_size_factors(self, house_count):
		# one factor per house, average 1, so the slider changes the spread and not the average;
		# the same seed always gives house i the same factor, whatever the village size
		random_numbers = np.random.default_rng([self._seed, LOAD_SIZE_STREAM_KEY])
		spread = self._load_size_spread

		return np.exp(spread * random_numbers.standard_normal(house_count) - spread**2 / 2)
