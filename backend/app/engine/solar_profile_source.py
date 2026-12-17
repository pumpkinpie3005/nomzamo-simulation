"""The interface every source of sunshine follows, so clear-sky and PVGIS data can be swapped."""

from abc import ABC, abstractmethod

import numpy as np


class SolarProfileSource(ABC):
	"""Gives the output per watt of panel for each hour (assumption C5). One village location for now."""

	@property
	@abstractmethod
	def label(self):
		# says where the numbers came from, so reports never pass calculated sun off as measured

		raise NotImplementedError

	@abstractmethod
	def hourly_factors(self, time_axis):
		# (hours,) output per watt of panel at the village for every hour of the run

		raise NotImplementedError

	def solar_for_days(self, house_count, time_axis, first_day, stop_day):
		# (hours, houses) for the chosen days; every house sees the same sun, so the rows are
		# repeated as a view and no memory is spent on copies (matters at 100,000 houses)
		hours = time_axis.hours_in_days(first_day, stop_day)
		series = self._checked_series(self.hourly_factors(time_axis), time_axis)[hours]

		return np.broadcast_to(series[:, None], (series.size, house_count))

	def first_sunny_hour(self, time_axis):
		# position of the first hour with any sunshine in the first 24 hours, or 0 when there is none
		factors = self._checked_series(self.hourly_factors(time_axis), time_axis)
		sunny = np.flatnonzero(factors[:24] > 0)

		return int(sunny[0]) if sunny.size else 0

	def solar_for(self, house_count, time_axis):
		# the whole run in one go

		return self.solar_for_days(house_count, time_axis, 0, time_axis.day_count)

	@staticmethod
	def _checked_series(series, time_axis):
		# a source that returns the wrong length or a negative number would corrupt every house
		series = np.asarray(series, dtype=float)
		if series.shape != (time_axis.hour_count,):
			raise ValueError("A solar source must give one value for each hour of the run.")

		if not np.all(np.isfinite(series)) or np.any(series < 0):
			raise ValueError("Solar values must be finite and not negative.")

		return series
