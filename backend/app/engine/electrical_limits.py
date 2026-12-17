"""The engineering limits a network must stay inside (assumption D9). All come from the settings."""

from backend.app import defaults


class ElectricalLimits:
	"""Limits that are not about one cable: how far a voltage may stray, how high the bus may be, how much may be lost."""

	def __init__(self, max_deviation_fraction, max_extra_low_voltage_volts, max_loss_fraction=None):
		# the deviation is a share of the bus voltage; the second limit is the top of extra-low voltage;
		# the loss limit is a share of the energy fed in, and None means the loss is not limited
		if not 0 < max_deviation_fraction <= 1:
			raise ValueError("The allowed voltage deviation must be above 0 and at most 1 (100%).")

		if max_extra_low_voltage_volts <= 0:
			raise ValueError("The extra-low-voltage limit must be above 0 V.")

		if max_loss_fraction is not None and not 0 < max_loss_fraction <= 1:
			raise ValueError("The allowed cable loss must be above 0 and at most 1 (100%).")

		self._max_deviation_fraction = max_deviation_fraction
		self._max_loss_fraction = max_loss_fraction
		self._max_extra_low_voltage = max_extra_low_voltage_volts

		return

	@classmethod
	def from_defaults(cls):
		# nothing is fixed in the code, so the engineer can change both

		return cls(
			defaults.MAX_VOLTAGE_DEVIATION_FRACTION,
			defaults.MAX_EXTRA_LOW_VOLTAGE_VOLTS,
			defaults.MAX_LOSS_FRACTION,
		)

	@property
	def max_deviation_fraction(self):
		# the most a node voltage may differ from the bus voltage, as a share of it

		return self._max_deviation_fraction

	@property
	def max_loss_fraction(self):
		# the most of the energy fed in that the cables may lose, or None when the loss is not limited

		return self._max_loss_fraction

	@property
	def max_extra_low_voltage_volts(self):
		# bus voltages above this fall under stricter safety rules that this tool does not model

		return self._max_extra_low_voltage

	def bus_voltage_is_extra_low(self, bus_voltage_volts):
		# true when the bus is at or below the extra-low-voltage limit

		return bus_voltage_volts <= self._max_extra_low_voltage
