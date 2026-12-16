"""What a quick look at the cables found for one hour of trades."""


class CableFlowReading:
	"""Loss, the busiest cable and the biggest voltage swing, with one number that says how hard the cables are pushed."""

	def __init__(self, loss_watt_hours, worst_loading_fraction, worst_voltage_swing_fraction):
		# loading is a share of a cable's safe current; the swing is a share of the bus voltage
		self.loss_watt_hours = float(loss_watt_hours)
		self.worst_loading_fraction = float(worst_loading_fraction)
		self.worst_voltage_swing_fraction = float(worst_voltage_swing_fraction)

		return

	def stress(self, max_voltage_swing_fraction):
		# 1 means the busiest cable or the most strained node is exactly at its limit, whichever comes first;
		# flows grow in step with the trade, so the trade can be divided by this to bring it to the limit
		swing_stress = self.worst_voltage_swing_fraction / max_voltage_swing_fraction

		return max(self.worst_loading_fraction, swing_stress)
