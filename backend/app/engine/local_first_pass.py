"""One pass of local-first matching on a tree: nearby sellers and buyers meet before leftovers go up (D10)."""

import numpy as np

from backend.app.engine.pass_outcome import PassOutcome


class LocalFirstPass:
	"""Sellers and buyers meet at their nearest shared node. Only the leftover climbs, within cable capacity."""

	def __init__(self, topology, edge_capacity_watt_hours):
		# the capacity is per node: the limit of the cable between the node and its parent
		self._parents = topology.parents
		self._levels = topology.levels
		self._capacity = np.asarray(edge_capacity_watt_hours, dtype=float)

		return

	def run(self, supply_watt_hours, demand_watt_hours):
		# supply and demand are one number per node, zero at junctions
		supply = np.array(supply_watt_hours, dtype=float)
		demand = np.array(demand_watt_hours, dtype=float)
		size = supply.size
		matched, passed_supply, passed_demand = np.zeros(size), np.zeros(size), np.zeros(size)
		for level in reversed(self._levels):
			self._meet_and_pass_up(level, supply, demand, matched, passed_supply, passed_demand)

		outcome = PassOutcome(self._parents, supply, demand, matched, passed_supply, passed_demand)
		self._share_down_the_tree(outcome)

		return outcome

	def _meet_and_pass_up(self, level, supply, demand, matched, passed_supply, passed_demand):
		# at each node the pools meet; what is left over, up to the cable's capacity, joins the parent's pool
		matched[level] = np.minimum(supply[level], demand[level])
		parents = self._parents[level]
		if parents[0] < 0:
			return

		room = self._capacity[level]
		passed_supply[level] = np.minimum(supply[level] - matched[level], room)
		passed_demand[level] = np.minimum(demand[level] - matched[level], room)
		np.add.at(supply, parents, passed_supply[level])
		np.add.at(demand, parents, passed_demand[level])

		return

	def _share_down_the_tree(self, outcome):
		# from the root down: a unit is sold or served at its own node, or goes up and shares the parent's fate
		own_sold = outcome.matched_fraction_of(outcome.supply_pool)
		own_served = outcome.matched_fraction_of(outcome.demand_pool)
		goes_up_supply = outcome.passed_fraction_of(outcome.supply_pool, outcome.passed_supply)
		goes_up_demand = outcome.passed_fraction_of(outcome.demand_pool, outcome.passed_demand)
		for level in self._levels:
			parents = np.where(self._parents[level] >= 0, self._parents[level], 0)
			above = self._parents[level] >= 0
			outcome.sold_share[level] = own_sold[level] + goes_up_supply[level] * np.where(
				above, outcome.sold_share[parents], 0.0
			)
			outcome.served_share[level] = own_served[level] + goes_up_demand[level] * np.where(
				above, outcome.served_share[parents], 0.0
			)

		return
