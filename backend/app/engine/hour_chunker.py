"""Cuts a long run into pieces of whole hours so a big village never holds a whole year in memory (T22)."""

import numpy as np

from backend.app import defaults


class HourChunker:
	"""Gives back views of the arrays, not copies."""

	def __init__(self, hours_per_chunk=defaults.CHUNK_HOURS):
		# a chunk must hold at least one hour or the run would never advance
		if hours_per_chunk < 1:
			raise ValueError("A chunk must hold at least one hour.")

		self._hours_per_chunk = int(hours_per_chunk)

		return

	def split(self, demand_watt_hours, solar_factors):
		# (demand, solar) pairs in time order; the last one is shorter if the hours do not divide evenly
		demand = np.asarray(demand_watt_hours)
		solar = np.asarray(solar_factors)
		if demand.shape[0] != solar.shape[0]:
			raise ValueError("Demand and solar factors must cover the same hours.")

		for first in range(0, demand.shape[0], self._hours_per_chunk):
			last = first + self._hours_per_chunk
			yield demand[first:last], solar[first:last]

		return
