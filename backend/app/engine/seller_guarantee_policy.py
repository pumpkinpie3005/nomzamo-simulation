"""Policy: a seller's battery never ends the hour lower than it would hold alone (D6)."""

import numpy as np

from backend.app.engine.trading_policy import TradingPolicy


class SellerGuaranteePolicy(TradingPolicy):
	"""Spare solar first tops the battery up to the shadow level; only the rest may be sold."""

	def sellable_watt_hours(
		self,
		spare_solar_watt_hours,
		own_discharge_watt_hours,
		battery_fleet,
		shadow_stored_watt_hours,
	):
		# solar that is needed to catch up with the shadow battery is kept; storage above the shadow is for sale
		spare = np.asarray(spare_solar_watt_hours, dtype=float)
		catch_up = battery_fleet.charge_needed_to_reach(shadow_stored_watt_hours)
		solar_for_sale = spare - np.minimum(spare, catch_up)
		storage_for_sale = battery_fleet.deliverable_above(
			shadow_stored_watt_hours, own_discharge_watt_hours
		)

		return solar_for_sale + storage_for_sale
