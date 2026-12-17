"""Works the pooled efficiency and transfer limit out of a layout, a converter and a bus voltage (D13)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.pooled_network import PooledNetwork
from backend.app.engine.tree_capacity import TreeCapacity


class PooledNetworkEstimator:
	"""Averages over every pair of houses, so the answer does not depend on where cohorts sit."""

	def __init__(
		self,
		bus_voltage_volts,
		step_hours=defaults.TIME_STEP_HOURS,
		typical_trade_watt_hours=defaults.TYPICAL_TRADE_WATT_HOURS,
		max_voltage_swing_fraction=defaults.MAX_VOLTAGE_DEVIATION_FRACTION,
	):
		# the typical trade sets how big a loss the average path has; it is an assumption, so it is editable
		self._bus_voltage = bus_voltage_volts
		self._step_hours = step_hours
		self._typical_trade = typical_trade_watt_hours
		self._swing = max_voltage_swing_fraction

		return

	def estimate(self, topology, converters):
		# converters give the efficiency at both ends of a trade, the layout gives the cable loss and the room
		converter = float(np.mean(converters.efficiency))
		path_loss = self._average_path_loss(topology)

		return PooledNetwork(converter**2 * (1.0 - path_loss), self._root_capacity(topology))

	def _average_path_loss(self, topology):
		# loss for a typical trade is flow x loop resistance of the path over V squared and the step; the resistance
		# is averaged over all pairs of houses, which for a tree is each cable's resistance times the pairs it separates
		count = topology.house_count
		if count < 2:
			return 0.0

		houses = np.zeros(topology.node_count)
		houses[:count] = 1.0
		below = topology.subtree_sums(houses)
		above = topology.segment_above_node
		resistance = np.zeros(topology.node_count)
		resistance[above >= 0] = topology.segments.loop_resistance_ohms()[above[above >= 0]]
		separated_pairs = below * (count - below)
		mean_ohms = float((resistance * separated_pairs).sum()) / (count * (count - 1) / 2)
		loss = self._typical_trade * mean_ohms / (self._bus_voltage**2 * self._step_hours)

		return min(loss, defaults.MAX_PATH_LOSS_FRACTION)

	def _root_capacity(self, topology):
		# energy that can cross the cables leaving the root in an hour: the most that can move between branches
		room = TreeCapacity(
			topology, self._bus_voltage, self._step_hours, self._swing
		).watt_hours_above_each_node()
		leaving_root = topology.parents == topology.root

		return float(room[leaving_root].sum())
