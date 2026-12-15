"""What the radial flow solver found, with the checks that follow from it."""

import numpy as np


class RadialFlowResult:
	"""Voltages, currents and losses for every hour; the last axis is nodes or segments."""

	def __init__(self, node_voltages, segment_currents, segment_losses, root_injection, converged):
		# all arrays have hours first, so a whole year is held in one object
		self._node_voltages = node_voltages
		self._segment_currents = segment_currents
		self._segment_losses = segment_losses
		self._root_injection = root_injection
		self._converged = converged

		return

	@property
	def node_voltages(self):
		# volts at each node; the root holds the bus voltage

		return self._node_voltages.copy()

	@property
	def segment_currents(self):
		# amps over each segment, positive towards the root

		return self._segment_currents.copy()

	@property
	def segment_losses_watts(self):
		# watts lost as heat in each segment's out-and-back cable

		return self._segment_losses.copy()

	@property
	def converged(self):
		# one flag per hour; false means the network cannot carry that hour's power

		return self._converged.copy()

	def total_loss_watts(self):
		# all cable losses in each hour

		return self._segment_losses.sum(axis=-1)

	def root_injection_watts(self):
		# the power the root node must put into the network (negative: it takes surplus out)

		return self._root_injection.copy()

	def worst_deviation_fraction(self, bus_voltage_volts):
		# the biggest gap from the bus voltage, above or below, as a share of it, in each hour
		gaps = np.abs(self._node_voltages - bus_voltage_volts)

		return gaps.max(axis=-1) / bus_voltage_volts
