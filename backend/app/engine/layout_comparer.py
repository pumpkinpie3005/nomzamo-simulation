"""Puts layouts side by side: size the equipment, choose the cable, add the yearly costs (T26, D15)."""

import numpy as np

from backend.app.engine.cancel_token import NEVER_CANCELLED
from backend.app.engine.layout_cost import LayoutCost
from backend.app.engine.layout_ranking import LayoutRanking


class LayoutComparer:
	"""A thin coordinator. Each step is done by the class that owns it."""

	def __init__(self, estimator, optimiser, selector, converters, costs):
		# composed from parts, so any of them can be swapped or tested alone
		self._estimator = estimator
		self._optimiser = optimiser
		self._selector = selector
		self._converters = converters
		self._costs = costs

		return

	def compare(
		self,
		layouts,
		demand_watt_hours,
		solar_factors,
		house_counts,
		house_power_watts,
		allowed_unmet,
		token=NEVER_CANCELLED,
	):
		# layouts is a dictionary of name to topology; house power is (hours, houses) for the cable checks
		costs = []
		standalone = 0.0
		for name, topology in layouts.items():
			token.raise_if_cancelled()  # each layout needs solver runs, so this is the natural place to stop
			cost, standalone = self._evaluate(
				name,
				topology,
				demand_watt_hours,
				solar_factors,
				house_counts,
				house_power_watts,
				allowed_unmet,
			)
			costs.append(cost)

		return LayoutRanking(standalone, costs)

	def _evaluate(self, name, topology, demand, solar, house_counts, house_power, allowed_unmet):
		# one layout: its pool, its sizing, its cable; the standalone cost does not depend on the layout
		pooled = self._estimator.estimate(topology, self._converters)
		sizing = self._optimiser.optimise(demand, solar, house_counts, pooled, allowed_unmet)
		selection = self._selector.select(topology, self._node_power(topology, house_power))
		cable = self._cable_cost(selection)

		cost = LayoutCost(name, sizing.linked_cost_rand(), selection, cable, sizing)

		return cost, sizing.standalone_cost_rand()

	def _cable_cost(self, selection):
		# the chosen cable spread over its life; nothing when no cable passed
		if not selection.has_choice():
			return 0.0

		return self._costs.cable_rand_per_year(selection.chosen.capital_cost_rand)

	def _node_power(self, topology, house_power):
		# junctions neither sell nor draw, so their columns are zero
		house_power = np.atleast_2d(np.asarray(house_power, dtype=float))
		power = np.zeros((house_power.shape[0], topology.node_count))
		power[:, : house_power.shape[1]] = house_power

		return power
