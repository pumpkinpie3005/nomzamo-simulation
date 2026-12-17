"""All price tiers of one hour of trading, added up for the balance, the losses and the money."""

import numpy as np


class LocalTradeResult:
	"""Solar energy is sold first at the solar price, then battery energy at the non-solar price."""

	def __init__(self, solar_tier, storage_tier):
		# each tier is a TierTrade for the same houses
		self.solar = solar_tier
		self.storage = storage_tier

		return

	@property
	def sent_watt_hours(self):
		# what each seller put in, both tiers together

		return self.solar.sent_watt_hours + self.storage.sent_watt_hours

	@property
	def received_watt_hours(self):
		# what each buyer took out, both tiers together

		return self.solar.received_watt_hours + self.storage.received_watt_hours

	@property
	def cable_loss_watt_hours(self):
		# bus-side energy lost in all the cables

		return self.solar.cable_loss_watt_hours + self.storage.cable_loss_watt_hours

	@property
	def converter_loss_watt_hours(self):
		# energy lost in the converters at both ends

		return self.solar.converter_loss_watt_hours + self.storage.converter_loss_watt_hours

	def balance_error_watt_hours(self):
		# zero when sent equals received plus every loss, in the whole hour

		return float(
			self.solar.balance_error_watt_hours() + self.storage.balance_error_watt_hours()
		)

	def total_traded_watt_hours(self):
		# energy that reached buyers

		return float(np.sum(self.received_watt_hours))
