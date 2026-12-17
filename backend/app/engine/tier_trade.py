"""One price tier of one hour of trading: who sold, who received and what each buyer is paying for."""

import numpy as np


class TierTrade:
	"""All energy is at the house terminals, except the cable loss which is bus-side."""

	def __init__(self, sent, received, sent_for_buyers, cable_loss, converter_loss):
		# sent_for_buyers is what left the sellers' terminals on each buyer's behalf, losses included
		self._sent = np.array(sent, dtype=float)
		self._received = np.array(received, dtype=float)
		self._sent_for_buyers = np.array(sent_for_buyers, dtype=float)
		self.cable_loss_watt_hours = float(cable_loss)
		self.converter_loss_watt_hours = float(converter_loss)

		return

	@classmethod
	def empty(cls, house_count):
		# a tier in which nothing was traded

		return cls(np.zeros(house_count), np.zeros(house_count), np.zeros(house_count), 0.0, 0.0)

	@property
	def sent_watt_hours(self):
		# what each seller put into its converter

		return self._sent.copy()

	@property
	def received_watt_hours(self):
		# what each buyer took out of its converter

		return self._received.copy()

	@property
	def sent_for_buyers_watt_hours(self):
		# the part of the sellers' output each buyer is charged for, so the buyers' shares add up to all that was sent

		return self._sent_for_buyers.copy()

	def balance_error_watt_hours(self):
		# sent minus received minus every loss; zero when all energy is accounted for
		losses = self.cable_loss_watt_hours + self.converter_loss_watt_hours

		return float(self._sent.sum() - self._received.sum() - losses)
