"""A two-house village (house 0 has a big panel, house 1 none) shared by the networked hour tests."""

import numpy as np

from backend.app.engine.dispatch_result import DispatchResult
from backend.app.engine.pv_fleet import PvFleet
from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.app.engine.standalone_shadow_fleet import StandaloneShadowFleet
from backend.app.engine.tariff_settings import TariffSettings
from backend.app.engine.trade_totals import TradeTotals
from backend.app.engine.trading_hour import TradingHour
from backend.app.engine.wallet_ledger import WalletLedger
from backend.app.engine.wallet_limited_trader import WalletLimitedTrader
from backend.tests.local_trade_examples import NEAR, matcher_for
from backend.tests.reference_equipment import reference_battery

TARIFFS = TariffSettings(
	solar_rand_per_kilowatt_hour=2.0,
	non_solar_rand_per_kilowatt_hour=3.0,
	network_fee_rand_per_kilowatt_hour=0.5,
)


class TwoHouseVillage:
	"""Builds the parts once, so a test can run hours and then look at any of them."""

	def __init__(self, policy, wallet_rand=10.0, panels=(100.0, 1e-9), lengths=(NEAR, NEAR)):
		# the reference battery (100 Wh, 20 Wh minimum, 50 Wh at the start) in both houses
		pv = PvFleet(np.array(panels))
		self.battery = reference_battery(capacity_watt_hours=[100.0, 100.0])
		shadow = StandaloneShadowFleet(pv, self.battery)
		matcher = matcher_for([2, 2, -1], list(lengths), 2)
		trader = WalletLimitedTrader(matcher, SettlementCalculator(TARIFFS))
		self.wallets = WalletLedger([wallet_rand, wallet_rand])
		self.totals = TradeTotals(2)
		self.shadow = shadow
		self.hour = TradingHour(pv, self.battery, shadow, policy, trader, self.wallets, self.totals)

	def run_hour(self, demand, factor):
		# one hour, balance-checked like a real run, and returned as a plain dictionary
		values = self.hour.run(np.array(demand, dtype=float), np.full(2, factor))
		DispatchResult(1, 2).verify_hour(0, values, 1e-9)

		return values
