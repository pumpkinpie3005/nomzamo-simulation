"""Runs a whole community study: every hour of a village, with trading, beside the standalone twins (D6, D7, D10)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.dispatch_result import DispatchResult
from backend.app.engine.standalone_shadow_fleet import StandaloneShadowFleet
from backend.app.engine.study_result import StudyResult
from backend.app.engine.trade_totals import TradeTotals
from backend.app.engine.trading_hour import TradingHour
from backend.app.engine.wallet_ledger import WalletLedger
from backend.app.engine.wallet_limited_trader import WalletLimitedTrader


class CommunityStudy:
	"""A thin coordinator: it builds the parts for one run and loops over the hours, nothing more."""

	def __init__(self, pv_fleet, battery_fleet, matcher, settlement_calculator, policy):
		# the equipment given here is never changed; every run works on its own copy of the batteries
		self._pv_fleet = pv_fleet
		self._battery_fleet = battery_fleet
		self._matcher = matcher
		self._calculator = settlement_calculator
		self._policy = policy

		return

	def run(
		self, demand_watt_hours, solar_factors, wallet_balances_rand, recorded_house_indices=None
	):
		# demand and solar are (hours, houses); wallets start at the given balances, one per house
		demand = np.asarray(demand_watt_hours, dtype=float)
		solar = np.asarray(solar_factors, dtype=float)
		self._check(demand, solar)
		battery = self._battery_fleet.copy()
		shadow = StandaloneShadowFleet(self._pv_fleet, battery)
		wallets = WalletLedger(wallet_balances_rand)
		totals = TradeTotals(demand.shape[1])
		trader = WalletLimitedTrader(self._matcher, self._calculator)
		hour = TradingHour(self._pv_fleet, battery, shadow, self._policy, trader, wallets, totals)
		dispatch = self._run_hours(hour, demand, solar, recorded_house_indices)

		return StudyResult(dispatch, totals, wallets, shadow.unmet_watt_hours)

	@staticmethod
	def _run_hours(hour, demand, solar, recorded_house_indices):
		# the only loop is over hours; every hour is checked for energy balance as it happens
		result = DispatchResult(demand.shape[0], demand.shape[1], recorded_house_indices)
		for hour_index in range(demand.shape[0]):
			values = hour.run(demand[hour_index], solar[hour_index])
			result.verify_hour(hour_index, values, defaults.ENERGY_BALANCE_TOLERANCE_WATT_HOURS)
			result.record_hour(hour_index, values)

		return result

	def _check(self, demand, solar):
		# misaligned arrays would give plausible but wrong answers, so refuse them up front
		count = self._pv_fleet.count
		if demand.shape != solar.shape or demand.ndim != 2 or demand.shape[1] != count:
			raise ValueError(
				"Demand and solar factors must both be (hours, houses), one column per house."
			)

		if np.any(demand < 0):
			raise ValueError("Demand cannot be negative.")

		return
