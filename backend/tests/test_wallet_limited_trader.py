"""Checks that buyers are never charged more than their wallets hold. Prices: solar R2, battery R3, fee R0.5 per kWh."""

import numpy as np
import pytest

from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.app.engine.tariff_settings import TariffSettings
from backend.app.engine.wallet_limited_trader import WalletLimitedTrader
from backend.tests.local_trade_examples import NEAR, matcher_for

TARIFFS = TariffSettings(
	solar_rand_per_kilowatt_hour=2.0,
	non_solar_rand_per_kilowatt_hour=3.0,
	network_fee_rand_per_kilowatt_hour=0.5,
)


def trader(lengths=(NEAR, NEAR), rounds=5):
	# house 0 sells, house 1 buys, joined through a hub
	matcher = matcher_for([2, 2, -1], list(lengths), 2)

	return WalletLimitedTrader(matcher, SettlementCalculator(TARIFFS), max_rounds=rounds)


def trade(wallet, wanted=100.0, **kwargs):
	return trader(**kwargs).trade([200.0, 0.0], [0.0, 0.0], [0.0, wanted], np.array([1.0, wallet]))


def test_a_buyer_with_a_big_wallet_gets_all_it_asked_for():
	result, settlement = trade(wallet=1.0)

	assert result.received_watt_hours[1] == pytest.approx(100.0)
	assert settlement.buyer_debits_rand[1] == pytest.approx(0.25, rel=1e-4)


def test_a_small_wallet_buys_only_what_it_can_pay_for():
	# R0.10 at R0.0025 per Wh (solar plus fee) buys 40 Wh
	result, settlement = trade(wallet=0.10)

	assert result.received_watt_hours[1] == pytest.approx(40.0, rel=1e-3)
	assert settlement.buyer_debits_rand[1] <= 0.10


def test_an_empty_wallet_buys_nothing():
	result, settlement = trade(wallet=0.0)

	assert result.received_watt_hours[1] == 0.0
	assert settlement.buyer_debits_rand[1] == 0.0


def test_when_the_rounds_run_out_the_buyer_who_cannot_pay_buys_nothing():
	# with no rounds allowed to shrink the request, a buyer who cannot pay is dropped for the hour
	result, settlement = trade(wallet=0.05, rounds=0)

	assert (settlement.buyer_debits_rand <= np.array([1.0, 0.05])).all()
	assert result.received_watt_hours[1] == 0.0


def test_enough_rounds_fit_a_long_cable_buyer_too():
	result, settlement = trade(wallet=0.05, lengths=(50.0, 50.0))

	assert 0.0 < result.received_watt_hours[1] < 100.0
	assert settlement.buyer_debits_rand[1] <= 0.05


def trade_with_balance(balance):
	# the buyer wants 100 Wh and its wallet holds the given balance
	return trader().trade([200.0, 0.0], [0.0, 0.0], [0.0, 100.0], np.array([1.0, balance]))


def test_a_wallet_a_rounding_hair_below_zero_does_not_break_a_buyer_who_buys_nothing():
	# a wallet spent to zero can end at -1e-13; a buyer who wants nothing must not be treated as short
	result, settlement = trader().trade(
		[200.0, 0.0], [0.0, 0.0], [0.0, 0.0], np.array([1.0, -1e-13])
	)

	assert np.isfinite(settlement.buyer_debits_rand).all()
	assert result.received_watt_hours.tolist() == [0.0, 0.0]


def test_a_buyer_with_a_hair_below_zero_in_its_wallet_who_wants_energy_buys_nothing():
	result, _ = trade_with_balance(-1e-13)

	assert result.received_watt_hours[1] == 0.0
