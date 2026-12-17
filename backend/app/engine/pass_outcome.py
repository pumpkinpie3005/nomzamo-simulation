"""What one local-first matching pass found, node by node (assumption D10)."""

import numpy as np


class PassOutcome:
	"""Pools, leftovers and shares for every node. Energy is bus-side watt-hours."""

	def __init__(self, parents, supply_pool, demand_pool, matched, passed_supply, passed_demand):
		# a pool is what met at a node; passed_ is what went on up to the parent
		self._parents = parents
		self.supply_pool = supply_pool
		self.demand_pool = demand_pool
		self.matched = matched
		self.passed_supply = passed_supply
		self.passed_demand = passed_demand
		self.sold_share = np.zeros(
			parents.size
		)  # of a unit entering a node's supply pool, the part finally sold
		self.served_share = np.zeros(parents.size)  # the same for the demand pool

		return

	def matched_fraction_of(self, pool):
		# the part of a pool matched at its own node, zero for an empty pool
		fraction = np.zeros(pool.shape)
		np.divide(self.matched, pool, out=fraction, where=pool > 0)

		return fraction

	def passed_fraction_of(self, pool, passed):
		# the part of a pool that went on to the parent, zero for an empty pool
		fraction = np.zeros(pool.shape)
		np.divide(passed, pool, out=fraction, where=pool > 0)

		return fraction

	def edge_flows_up_and_down(self):
		# per node, the energy that really crossed the cable above it: surplus going up, deficit coming down
		has_parent = self._parents >= 0
		parent = np.where(has_parent, self._parents, 0)
		up = np.where(has_parent, self.passed_supply * self.sold_share[parent], 0.0)
		down = np.where(has_parent, self.passed_demand * self.served_share[parent], 0.0)

		return up, down

	def total_matched(self):
		# energy bought and sold in the whole hour

		return float(self.matched.sum())
