"""Turns one hour of traded energy into money (assumption D4)."""

import numpy as np

from backend.app.engine.hour_settlement import HourSettlement


class SettlementCalculator:
	"""Sellers earn for energy sent, buyers pay for energy delivered, and a fee is added."""

	def __init__(self, tariffs):
		# prices come from the settings in R per Wh, so nothing is fixed here
		self._solar_price = tariffs.solar_rand_per_watt_hour()
		self._non_solar_price = tariffs.non_solar_rand_per_watt_hour()
		self._fee_price = tariffs.network_fee_rand_per_watt_hour()

		return

	def settle(self, sent_solar_watt_hours, sent_storage_watt_hours, received_watt_hours):
		# one hour; every argument is one number per house, measured at the house terminals
		solar = np.asarray(sent_solar_watt_hours, dtype=float)
		storage = np.asarray(sent_storage_watt_hours, dtype=float)
		received = np.asarray(received_watt_hours, dtype=float)
		self._check(solar, storage, received)
		credits = solar * self._solar_price + storage * self._non_solar_price
		pool_price = self._pool_price(credits.sum(), (solar + storage).sum())
		fee = received * self._fee_price

		return HourSettlement(credits, received * pool_price + fee, fee)

	@staticmethod
	def _pool_price(total_credit_rand, total_sent_watt_hours):
		# buyers are not matched to one seller, so they pay the average price of everything sent
		if total_sent_watt_hours <= 0:
			return 0.0

		return total_credit_rand / total_sent_watt_hours

	@staticmethod
	def _check(solar, storage, received):
		# the same number of houses everywhere, and no negative energy
		if not solar.shape == storage.shape == received.shape or solar.ndim != 1:
			raise ValueError(
				"Give one value per house for solar sent, storage sent and energy received."
			)

		if np.any(solar < 0) or np.any(storage < 0) or np.any(received < 0):
			raise ValueError("Energy sent or received cannot be negative.")

		return
