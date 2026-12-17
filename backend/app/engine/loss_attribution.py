"""Works out who pays for the energy lost in the cables, from one matching pass (assumptions D4a, D10)."""

import numpy as np


class LossAttribution:
	"""A buyer pays for the losses along the paths its energy took, from the seller to itself."""

	def __init__(self, topology, bus_voltage_volts, step_hours):
		# loss on a cable is I squared R, which for a flow of F watt-hours is F squared R over V squared and the step
		self._parents = topology.parents
		self._levels = topology.levels
		above = topology.segment_above_node
		self._resistance = np.zeros(topology.node_count)
		self._resistance[above >= 0] = topology.segments.loop_resistance_ohms()[above[above >= 0]]
		self._divisor = bus_voltage_volts**2 * step_hours

		return

	def loss_per_watt_hour_on_each_cable(self, outcome):
		# the share of every watt-hour that crosses a cable which is lost on it (zero where nothing flows)
		up, down = outcome.edge_flows_up_and_down()

		return (up + down) * self._resistance / self._divisor

	def total_loss_watt_hours(self, outcome):
		# every cable's loss added up for the hour
		up, down = outcome.edge_flows_up_and_down()
		rate = self.loss_per_watt_hour_on_each_cable(outcome)

		return float((rate * (up + down)).sum())

	def cost_per_served_watt_hour(self, outcome):
		# for each node, the loss per watt-hour its own demand was served with, seller side and buyer side together
		rate = self.loss_per_watt_hour_on_each_cable(outcome)
		seller_side = self._seller_side_average(outcome, rate)
		goes_up = outcome.passed_fraction_of(outcome.demand_pool, outcome.passed_demand)
		own_served = outcome.matched_fraction_of(outcome.demand_pool)
		beyond = self._cost_beyond_each_node(outcome, rate, seller_side, own_served, goes_up)
		share = outcome.served_share
		parent = np.where(self._parents >= 0, self._parents, 0)
		parent_share = np.where(self._parents >= 0, share[parent], 0.0)
		numerator = own_served * seller_side + goes_up * parent_share * beyond

		return np.divide(numerator, share, out=np.zeros(share.shape), where=share > 0)

	def _seller_side_average(self, outcome, rate):
		# at each node, the average loss per watt-hour that the supply in its pool had already suffered on the way
		weighted = np.zeros(rate.size)
		average = np.zeros(rate.size)
		for level in reversed(self._levels):
			pool = outcome.supply_pool[level]
			average[level] = np.divide(
				weighted[level], pool, out=np.zeros(pool.shape), where=pool > 0
			)
			if self._parents[level][0] < 0:
				continue

			carried = rate[level] + average[level]
			np.add.at(weighted, self._parents[level], outcome.passed_supply[level] * carried)

		return average

	def _cost_beyond_each_node(self, outcome, rate, seller_side, own_served, goes_up):
		# for a watt-hour of unmet demand leaving a node upward and later served, its expected loss from that
		# cable onward; worked from the root down because each node needs its parent's answer first
		share = outcome.served_share
		beyond = np.zeros(rate.size)
		for level in self._levels[1:]:
			parent = self._parents[level]
			parent_up = np.where(self._parents[parent] >= 0, goes_up[parent], 0.0)
			grand_share = np.where(self._parents[parent] >= 0, share[self._parents[parent]], 0.0)
			later = (
				own_served[parent] * seller_side[parent] + parent_up * grand_share * beyond[parent]
			)
			served_here = share[parent]
			expected = np.divide(
				later, served_here, out=np.zeros(later.shape), where=served_here > 0
			)
			beyond[level] = rate[level] + expected

		return beyond
