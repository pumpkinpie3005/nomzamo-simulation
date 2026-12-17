"""A whole village network reduced to two numbers for the cohort-level sizing (D13)."""


class PooledNetwork:
	"""Everything that is sent goes into one pool, and what comes out is the efficiency share of it."""

	def __init__(self, efficiency, transfer_limit_watt_hours):
		# efficiency is the share of sent energy that arrives; the limit is the most that can be sent in one hour
		if not 0 < efficiency <= 1:
			raise ValueError("Pooled network efficiency must be above 0 and at most 1.")

		if transfer_limit_watt_hours < 0:
			raise ValueError("The transfer limit cannot be negative.")

		self._efficiency = float(efficiency)
		self._transfer_limit_watt_hours = float(transfer_limit_watt_hours)

		return

	@property
	def efficiency(self):
		# the share of sent energy that arrives, converters and cables together

		return self._efficiency

	@property
	def transfer_limit_watt_hours(self):
		# the most energy the whole village can send in one hour

		return self._transfer_limit_watt_hours
