"""Simulates sized equipment to see which houses really meet the service target (E2)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine
from backend.app.engine.sizing_check import SizingCheck


class SizingVerifier:
	"""Runs every house alone with its own equipment, using the same dispatch rules as the study."""

	def __init__(self, tolerance=defaults.SIZING_TOLERANCE):
		# the tolerance is a share of demand
		self._tolerance = tolerance

		return

	def check(
		self,
		sizing,
		demand_watt_hours,
		solar_factors,
		allowed_unmet_fraction=defaults.ALLOWED_UNMET_DEMAND_FRACTION,
		**battery_rules,
	):
		# battery_rules must be the ones the sizes were worked out with
		demand = np.asarray(demand_watt_hours, dtype=float)
		run = HourlyDispatchEngine(verify_each_hour=False).run(
			sizing.pv_fleet(),
			sizing.battery_fleet(**battery_rules),
			demand,
			solar_factors,
			recorded_house_indices=[],
		)
		unmet = run.total_watt_hours("unmet_demand_watt_hours")
		total = demand.sum(axis=0)
		fraction = np.divide(unmet, total, out=np.zeros(total.shape), where=total > 0)

		return SizingCheck(fraction, allowed_unmet_fraction, self._tolerance)
