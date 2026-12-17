"""One hour of a networked village: serve the own load, offer what is spare, trade, then charge (C7, D6, D10)."""

import numpy as np

from backend.app.engine.own_load_stage import OwnLoadStage


class TradingHour:
	"""Joins the stages of an hour. The rules of each stage live in the classes it is given."""

	def __init__(self, pv_fleet, battery_fleet, shadow_fleet, policy, trader, wallets, totals):
		# every part is passed in, so any of them can be swapped (another policy, another matcher inside the trader)
		self._pv_fleet = pv_fleet
		self._battery_fleet = battery_fleet
		self._shadow_fleet = shadow_fleet
		self._policy = policy
		self._trader = trader
		self._wallets = wallets
		self._totals = totals

		return

	def run(self, demand_watt_hours, solar_factors):
		# returns the series for DispatchResult; the standalone twin goes first so the policy can compare with it
		self._shadow_fleet.step(demand_watt_hours, solar_factors)
		own = OwnLoadStage(self._pv_fleet, self._battery_fleet, demand_watt_hours, solar_factors)
		solar_offer, storage_offer = self._offers(own)
		trade, settlement = self._trader.trade(
			solar_offer, storage_offer, own.unmet_watt_hours, self._wallets.balances_rand
		)
		settlement.apply_to(self._wallets)
		self._totals.record_hour(trade, settlement)

		return self._finish(own, trade)

	def _offers(self, own):
		# the policy says how much each house may sell; solar goes first, and a house that is short buys, not sells
		sellable = self._policy.sellable_watt_hours(
			own.spare_solar_watt_hours,
			own.battery_discharge_watt_hours,
			self._battery_fleet,
			self._shadow_fleet.stored_watt_hours,
		)
		sellable = np.where(own.unmet_watt_hours > 0, 0.0, sellable)
		solar_offer = np.minimum(sellable, own.spare_solar_watt_hours)

		return solar_offer, sellable - solar_offer

	def _finish(self, own, trade):
		# sold storage leaves the battery, unsold sun charges it, and what the battery cannot take is wasted
		sold_storage = self._battery_fleet.discharge(trade.storage.sent_watt_hours)
		# a seller can send a hair more than its spare sun through converter rounding, which must not become negative
		unsold_solar = np.maximum(own.spare_solar_watt_hours - trade.solar.sent_watt_hours, 0.0)
		into_battery = self._battery_fleet.charge(unsold_solar)
		bought = trade.received_watt_hours

		return {
			"pv_generation_watt_hours": own.pv_watt_hours,
			"demand_watt_hours": own.demand_watt_hours,
			"demand_served_watt_hours": own.served_watt_hours + bought,
			"unmet_demand_watt_hours": own.unmet_watt_hours - bought,
			"charge_watt_hours": into_battery,
			"discharge_watt_hours": own.battery_discharge_watt_hours + sold_storage,
			"curtailment_watt_hours": unsold_solar - into_battery,
			"energy_sold_watt_hours": trade.sent_watt_hours,
			"energy_bought_watt_hours": bought,
			"state_of_charge_fraction": self._battery_fleet.state_of_charge_fraction(),
			"stored_watt_hours": self._battery_fleet.stored_watt_hours,
		}
