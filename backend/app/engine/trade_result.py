"""What the trade matcher found for one hour: energy sent, energy received and every loss."""

import numpy as np


class TradeResult:
	"""Energy is measured at the house terminals. The balance check ties every watt-hour together."""

	def __init__(
		self, sent_watt_hours, received_watt_hours, cable_loss_watt_hours, converter_loss_watt_hours
	):
		# sent and received are per house; the two losses are totals for the hour
		self._sent = np.array(sent_watt_hours, dtype=float)
		self._received = np.array(received_watt_hours, dtype=float)
		self.cable_loss_watt_hours = float(cable_loss_watt_hours)
		self.converter_loss_watt_hours = float(converter_loss_watt_hours)

		return

	@property
	def sent_watt_hours(self):
		# what each house put into its converter to sell

		return self._sent.copy()

	@property
	def received_watt_hours(self):
		# what each house got out of its converter after buying

		return self._received.copy()

	def balance_error_watt_hours(self):
		# sent minus received minus both losses; zero when no energy is lost or made up
		losses = self.cable_loss_watt_hours + self.converter_loss_watt_hours

		return float(self._sent.sum() - self._received.sum() - losses)
