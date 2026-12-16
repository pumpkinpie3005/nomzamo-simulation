"""A DC converter between a house and the network: efficiency, standby draw and a power rating."""

import numpy as np

from backend.app import defaults


class ConverterModel:
	"""Numbers may be single values or one per house, so mixed equipment needs no loop (D8)."""

	def __init__(self, efficiency, standby_watts, rated_watts):
		# efficiency is a fraction above 0 and at most 1; standby may be 0; the rating must be above 0
		self._efficiency = np.asarray(efficiency, dtype=float)
		self._standby_watts = np.asarray(standby_watts, dtype=float)
		self._rated_watts = np.asarray(rated_watts, dtype=float)
		self._check()

		return

	@classmethod
	def from_defaults(cls):
		# every number comes from defaults.py, so none are fixed in the code

		return cls(
			defaults.CONVERTER_EFFICIENCY,
			defaults.CONVERTER_STANDBY_WATTS,
			defaults.CONVERTER_RATED_WATTS,
		)

	def _check(self):
		# a NaN fails every comparison below, so it is caught here too
		if not np.all((self._efficiency > 0) & (self._efficiency <= 1)):
			raise ValueError("Converter efficiency must be above 0 and at most 1.")

		if not np.all(self._standby_watts >= 0):
			raise ValueError("Converter standby power cannot be negative.")

		if not np.all(self._rated_watts > 0):
			raise ValueError("Converter rating must be above 0.")

		return

	@property
	def efficiency(self):
		# a copy; one number or one per house

		return self._efficiency.copy()

	@property
	def rated_watts(self):
		# a copy; the most power each converter accepts at its input

		return self._rated_watts.copy()

	def delivered_watts(self, input_watts):
		# power beyond the rating is not passed on; what is passed on loses the efficiency share
		accepted = np.minimum(self._not_negative(input_watts), self._rated_watts)

		return accepted * self._efficiency

	def loss_watts(self, input_watts):
		# the part of the accepted power that turns into heat
		accepted = np.minimum(self._not_negative(input_watts), self._rated_watts)

		return accepted * (1.0 - self._efficiency)

	def input_watts_for(self, delivered_watts):
		# what has to go in to get a wanted amount out; the caller checks it against max_delivered_watts
		return self._not_negative(delivered_watts) / self._efficiency

	def max_delivered_watts(self):
		# the most the converter can ever hand on

		return self._rated_watts * self._efficiency

	def exceeds_rating(self, network_power_watts):
		# power put into the network (positive) must leave the converter within its output limit,
		# and power drawn from it (negative) must enter within its input rating
		power = np.asarray(network_power_watts, dtype=float)
		limit = np.where(power >= 0, self.max_delivered_watts(), self._rated_watts)

		return np.abs(power) > limit

	def standby_watt_hours(self, connected_hours):
		# energy a connected converter uses just by being switched on
		return self._standby_watts * self._not_negative(connected_hours)

	@staticmethod
	def _not_negative(values):
		# direction of flow is the network's job, so the converter only sees sizes
		array = np.asarray(values, dtype=float)
		if np.any(array < 0):
			raise ValueError(
				"Power and hours must be not negative here; the network handles direction."
			)

		return array
