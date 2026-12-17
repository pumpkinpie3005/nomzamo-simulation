"""How much energy each cable can pass in one hour without breaking a current or voltage limit (D10)."""

import numpy as np

from backend.app import defaults


class TreeCapacity:
	"""One number per node: the limit of the cable between that node and its parent."""

	def __init__(
		self,
		topology,
		bus_voltage_volts,
		step_hours,
		max_voltage_swing_fraction,
		margin_fraction=defaults.TRADE_CAPACITY_MARGIN,
	):
		# the margin keeps a little room for the loss and sag that the matching ignores
		self._topology = topology
		self._bus_voltage = bus_voltage_volts
		self._step_hours = step_hours
		self._max_swing = max_voltage_swing_fraction
		self._margin = margin_fraction

		return

	def watt_hours_above_each_node(self):
		# bus-side energy per hour; the root has no cable above it, so its entry is 0
		segments = self._topology.segments
		above = self._topology.segment_above_node
		safe_amps = 1.0 / segments.loading_fraction(np.ones(segments.count))
		swing_amps = self._max_swing * self._bus_voltage / self._deepest_path_ohms()
		amps = np.zeros(self._topology.node_count)
		has_cable = above >= 0
		amps[has_cable] = np.minimum(safe_amps[above[has_cable]], swing_amps[has_cable])

		return amps * self._bus_voltage * self._step_hours * (1.0 - self._margin)

	def _deepest_path_ohms(self):
		# for each node, the longest run of cable from the root to any house in the branch below it;
		# a cable may use only its share of the voltage allowance along that run, so that no path can
		# add up to more than the allowance in total
		segments = self._topology.segments
		deepest = self._topology.cumulative_from_root(segments.loop_resistance_ohms())
		parents = self._topology.parents
		for level in reversed(self._topology.levels[1:]):
			np.maximum.at(deepest, parents[level], deepest[level])

		return np.where(deepest > 0, deepest, 1.0)
