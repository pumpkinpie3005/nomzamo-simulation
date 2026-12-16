"""Policy: sell spare solar and drain the battery to its minimum charge (D6)."""

import numpy as np

from backend.app.engine.trading_policy import TradingPolicy


class UnrestrictedPolicy(TradingPolicy):
	"""Shows what trading could do with no protection for the seller. A house may end up worse off."""

	def sellable_watt_hours(
		self,
		spare_solar_watt_hours,
		own_discharge_watt_hours,
		battery_fleet,
		shadow_stored_watt_hours,
	):
		# a reserve of zero means only the battery's own minimum charge holds the seller back
		spare = np.asarray(spare_solar_watt_hours, dtype=float)
		from_storage = battery_fleet.deliverable_above(
			np.zeros(spare.shape), own_discharge_watt_hours
		)

		return spare + from_storage
