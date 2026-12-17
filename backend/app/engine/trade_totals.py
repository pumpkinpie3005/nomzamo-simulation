"""Adds up, hour by hour, what each house sold, bought and paid, and what the network lost (D4a, D7)."""

import numpy as np


class TradeTotals:
	"""One running total per house for energy and money, plus the village-wide losses."""

	def __init__(self, house_count):
		# everything starts at zero; money is in rand and energy in watt-hours at the house terminals
		self._sent = np.zeros(house_count)
		self._received = np.zeros(house_count)
		self._credits = np.zeros(house_count)
		self._debits = np.zeros(house_count)
		self._fees = np.zeros(house_count)
		self._cable_loss = 0.0
		self._converter_loss = 0.0

		return

	def record_hour(self, trade, settlement):
		# trade is a LocalTradeResult and settlement the HourSettlement made from it
		self._sent += trade.sent_watt_hours
		self._received += trade.received_watt_hours
		self._credits += settlement.seller_credits_rand
		self._debits += settlement.buyer_debits_rand
		self._fees += settlement.fee_rand
		self._cable_loss += trade.cable_loss_watt_hours
		self._converter_loss += trade.converter_loss_watt_hours

		return

	@property
	def net_bill_rand(self):
		# what each house paid minus what it earned; below zero means the house made money

		return self._debits - self._credits

	@property
	def sent_watt_hours(self):
		# energy each house sold, measured at its terminals

		return self._sent.copy()

	@property
	def received_watt_hours(self):
		# energy each house bought, measured at its terminals

		return self._received.copy()

	@property
	def cable_loss_watt_hours(self):
		# bus-side energy lost in the cables over the whole run

		return self._cable_loss

	@property
	def converter_loss_watt_hours(self):
		# energy lost in the converters over the whole run

		return self._converter_loss

	def network_income_rand(self):
		# the network keeps only the fees (D4a)

		return float(self._fees.sum())

	def balance_error_watt_hours(self):
		# energy sent minus energy received minus every loss; zero when all energy is accounted for

		return float(
			self._sent.sum() - self._received.sum() - self._cable_loss - self._converter_loss
		)
