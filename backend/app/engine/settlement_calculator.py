"""Turns one hour of traded energy into money (assumption D4a)."""

from backend.app.engine.hour_settlement import HourSettlement


class SettlementCalculator:
	"""Sellers earn for energy sent. Buyers pay for the energy sent on their behalf, cable loss included, plus a fee."""

	def __init__(self, tariffs):
		# prices come from the settings in R per Wh, so nothing is fixed here
		self._solar_price = tariffs.solar_rand_per_watt_hour()
		self._non_solar_price = tariffs.non_solar_rand_per_watt_hour()
		self._fee_price = tariffs.network_fee_rand_per_watt_hour()

		return

	def settle(self, trade):
		# one hour; the trade is a LocalTradeResult, so every amount is one number per house
		credits = self._rand_for(trade.solar.sent_watt_hours, trade.storage.sent_watt_hours)
		charged = self._rand_for(
			trade.solar.sent_for_buyers_watt_hours, trade.storage.sent_for_buyers_watt_hours
		)
		fee = trade.received_watt_hours * self._fee_price

		return HourSettlement(credits, charged + fee, fee)

	def _rand_for(self, solar_watt_hours, storage_watt_hours):
		# solar energy at the solar price, battery energy at the non-solar price

		return solar_watt_hours * self._solar_price + storage_watt_hours * self._non_solar_price
