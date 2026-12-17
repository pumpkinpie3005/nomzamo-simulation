"""Runs a whole community study: every hour of a village, with trading, beside the standalone twins (D6, D7, D10)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.cancel_token import NEVER_CANCELLED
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
		# demand and solar are (hours, houses); this is the one-chunk case of run_in_chunks
		demand = np.asarray(demand_watt_hours, dtype=float)
		solar = np.asarray(solar_factors, dtype=float)

		return self.run_in_chunks(
			[(demand, solar)], demand.shape[0], wallet_balances_rand, recorded_house_indices
		)

	def run_in_chunks(
		self,
		chunks,
		hour_count,
		wallet_balances_rand,
		recorded_house_indices=None,
		token=NEVER_CANCELLED,
	):
		# chunks yield (demand, solar) pairs one after another, each (hours, houses), so a long run for a big village
		# never holds all its hours in memory; batteries, twins and wallets carry on from one chunk to the next
		battery = self._battery_fleet.copy()
		shadow = StandaloneShadowFleet(self._pv_fleet, battery)
		wallets = WalletLedger(wallet_balances_rand)
		totals = TradeTotals(self._pv_fleet.count)
		trader = WalletLimitedTrader(self._matcher, self._calculator)
		hour = TradingHour(self._pv_fleet, battery, shadow, self._policy, trader, wallets, totals)
		dispatch = DispatchResult(hour_count, self._pv_fleet.count, recorded_house_indices)
		hours_done = 0
		for demand, solar in chunks:
			token.raise_if_cancelled()  # a chunk is a few whole days, so stopping here leaves nothing half-done
			self._check(demand, solar)
			self._run_hours(hour, dispatch, demand, solar, hours_done)
			hours_done += demand.shape[0]

		if hours_done != hour_count:
			raise ValueError(f"The chunks hold {hours_done} hours but {hour_count} were expected.")

		return StudyResult(dispatch, totals, wallets, shadow.unmet_watt_hours)

	@staticmethod
	def _run_hours(hour, dispatch, demand, solar, first_hour_index):
		# the only loop is over hours; every hour is checked for energy balance as it happens
		for step in range(demand.shape[0]):
			values = hour.run(demand[step], solar[step])
			dispatch.verify_hour(
				first_hour_index + step, values, defaults.ENERGY_BALANCE_TOLERANCE_WATT_HOURS
			)
			dispatch.record_hour(first_hour_index + step, values)

		return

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
