"""Finds the cheapest panel and battery for one representative house of a cohort (E1, E2)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.sizing_model import SizingModel
from backend.app.engine.sizing_result import SizingResult


class CohortSizingOptimiser:
	"""Turns costs and a service target into a SizingResult. The maths is in SizingModel."""

	def __init__(self, costs=None, **battery_rules):
		# battery_rules override the battery settings in SizingModel, such as efficiencies and power limits
		self._costs = costs if costs is not None else CostAssumptions()
		self._battery_rules = battery_rules

		return

	def optimise(
		self,
		demand_watt_hours,
		solar_factors,
		allowed_unmet_fraction=defaults.ALLOWED_UNMET_DEMAND_FRACTION,
	):
		# demand is one house's energy each hour; the sizes returned meet the target for that run
		if not 0 <= allowed_unmet_fraction <= 1:
			raise ValueError("The allowed unmet share must be between 0 and 1.")

		model = SizingModel(
			demand_watt_hours,
			solar_factors,
			self._costs.pv_rand_per_watt_per_year(),
			self._costs.battery_rand_per_watt_hour_per_year(),
			**self._battery_rules,
		)
		panel_watts, battery_watt_hours, unmet = model.solve(allowed_unmet_fraction)
		annual_cost = self._annual_cost(panel_watts, battery_watt_hours)
		total_demand = float(np.sum(demand_watt_hours))

		return SizingResult(
			panel_watts,
			battery_watt_hours,
			annual_cost,
			unmet / total_demand if total_demand > 0 else 0.0,
		)

	def _annual_cost(self, panel_watts, battery_watt_hours):
		# panel and battery each cost their yearly share of the purchase price

		return (
			panel_watts * self._costs.pv_rand_per_watt_per_year()
			+ battery_watt_hours * self._costs.battery_rand_per_watt_hour_per_year()
		)
