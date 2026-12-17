"""Picks the hours that test the cables hardest: the most surplus and the most deficit (T27c, D15)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.extreme_hour import ExtremeHour


class CableCheckHours:
	"""Reads the whole run in chunks and returns the house power of just those two hours."""

	def __init__(self, converters, step_hours=defaults.TIME_STEP_HOURS):
		# no house can send or draw more than its converter allows, so the picked power is held to the rating
		self._converters = converters
		self._step_hours = step_hours

		return

	def pick(self, inputs):
		# (2, houses) in watts: first the hour with the most surplus in the village, then the most deficit
		fleet = inputs.population.pv_fleet()
		surplus = ExtremeHour()
		deficit = ExtremeHour()
		for demand, solar in inputs.chunks():
			net = fleet.output_for(solar) - demand
			totals = net.sum(axis=1)
			surplus.offer(net, totals)
			deficit.offer(net, -totals)

		rows = np.vstack([surplus.row(), deficit.row()]) / self._step_hours
		rated = np.asarray(self._converters.rated_watts, dtype=float)

		return np.clip(rows, -rated, rated)
