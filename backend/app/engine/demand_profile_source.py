"""The interface every source of household demand follows, so sources can be swapped."""

from abc import ABC, abstractmethod


class DemandProfileSource(ABC):
	"""Gives hourly demand (Wh) for every house. Synthetic, uploaded and RAMP sources all follow this."""

	@abstractmethod
	def demand_for_days(self, population, time_axis, first_day, stop_day):
		# (hours, houses) demand for days first_day up to but not including stop_day;
		# asking for a few days at a time lets very large villages run in chunks

		raise NotImplementedError

	def demand_for(self, population, time_axis):
		# the whole run in one go, which is fine for villages up to a few thousand houses

		return self.demand_for_days(population, time_axis, 0, time_axis.day_count)
