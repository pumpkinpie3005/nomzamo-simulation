"""Policy: sell only spare solar, never the battery (D6)."""

import numpy as np

from backend.app.engine.trading_policy import TradingPolicy


class SurplusOnlyPolicy(TradingPolicy):
	"""The simplest rule. A house with a flat battery can still sell sunshine it did not use."""

	def sellable_watt_hours(
		self,
		spare_solar_watt_hours,
		own_discharge_watt_hours,
		battery_fleet,
		shadow_stored_watt_hours,
	):
		# the battery is left out, so nothing else is needed
		return np.array(spare_solar_watt_hours, dtype=float)
