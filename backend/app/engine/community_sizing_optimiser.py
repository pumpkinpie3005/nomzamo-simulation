"""Sizes a whole village by cohort, linked and standalone, so the saving from linking can be read off (T24, D13)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.cohort_sizing_optimiser import CohortSizingOptimiser
from backend.app.engine.community_sizing_model import CommunitySizingModel
from backend.app.engine.community_sizing_result import CommunitySizingResult
from backend.app.engine.cost_assumptions import CostAssumptions


class CommunitySizingOptimiser:
	"""A screening tool. It answers how much equipment linking could save, before cables are costed."""

	def __init__(self, costs=None, **battery_rules):
		# the same battery rules go to the linked programme and to the standalone sizing, so the two are comparable
		self._costs = costs if costs is not None else CostAssumptions()
		self._battery_rules = battery_rules

		return

	def optimise(
		self,
		demand_watt_hours,
		solar_factors,
		house_counts,
		network,
		allowed_unmet_fraction=defaults.ALLOWED_UNMET_DEMAND_FRACTION,
	):
		# demand and solar are (hours, cohorts) for one typical house of each cohort
		demand = np.asarray(demand_watt_hours, dtype=float)
		solar = np.asarray(solar_factors, dtype=float)
		model = CommunitySizingModel(
			demand,
			solar,
			house_counts,
			self._costs.pv_rand_per_watt_per_year(),
			self._costs.battery_rand_per_watt_hour_per_year(),
			network,
			**self._battery_rules,
		)
		panel_watts, battery_watt_hours = model.solve(allowed_unmet_fraction)
		standalone = self._standalone(demand, solar, allowed_unmet_fraction)

		return CommunitySizingResult(
			house_counts,
			(panel_watts, battery_watt_hours),
			self._cost_each(panel_watts, battery_watt_hours),
			(
				np.array([one.panel_watts for one in standalone]),
				np.array([one.battery_watt_hours for one in standalone]),
			),
			np.array([one.annual_cost_rand for one in standalone]),
		)

	def _standalone(self, demand, solar, allowed_unmet_fraction):
		# every cohort sized on its own, one typical house at a time
		single = CohortSizingOptimiser(self._costs, **self._battery_rules)

		return [
			single.optimise(demand[:, k], solar[:, k], allowed_unmet_fraction)
			for k in range(demand.shape[1])
		]

	def _cost_each(self, panel_watts, battery_watt_hours):
		# the yearly cost of one house of each cohort

		return (
			panel_watts * self._costs.pv_rand_per_watt_per_year()
			+ battery_watt_hours * self._costs.battery_rand_per_watt_hour_per_year()
		)
