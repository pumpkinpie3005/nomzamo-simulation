"""Checks the money of an hour against hand calculations. Prices: solar R2, battery R3, fee R0.5 per kWh."""

import pytest

from backend.app.engine.local_trade_result import LocalTradeResult
from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.app.engine.tariff_settings import TariffSettings
from backend.app.engine.tier_trade import TierTrade
from backend.app.engine.wallet_ledger import WalletLedger
from backend.tests.local_trade_examples import user_example_matcher

TARIFFS = TariffSettings(
	solar_rand_per_kilowatt_hour=2.0,
	non_solar_rand_per_kilowatt_hour=3.0,
	network_fee_rand_per_kilowatt_hour=0.5,
)
NOTHING = [0.0, 0.0, 0.0]


def tier(sent, received, charged=None):
	# three houses: house 0 sells, house 1 buys, house 2 does nothing unless the test says so;
	# unless said otherwise, buyers are charged for exactly what was sent
	charged = charged if charged is not None else received
	return TierTrade(sent, received, charged, 0.0, 0.0)


def settle(solar, storage=None):
	return SettlementCalculator(TARIFFS).settle(
		LocalTradeResult(solar, storage or tier(NOTHING, NOTHING))
	)


def test_a_lossless_30_wh_solar_trade_gives_the_prototype_amounts():
	# credit 30 Wh x R0.002 = R0.06, fee 30 x R0.0005 = R0.015, buyer pays R0.075
	result = settle(tier([30.0, 0.0, 0.0], [0.0, 30.0, 0.0]))

	assert result.seller_credits_rand.tolist() == pytest.approx([0.06, 0.0, 0.0])
	assert result.fee_rand.tolist() == pytest.approx([0.0, 0.015, 0.0])
	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.075, 0.0])
	assert result.network_balance_rand() == pytest.approx(0.015)


def test_the_buyer_pays_for_the_loss_on_the_way_as_well_as_for_what_arrives():
	# 33 Wh sent so that 30 Wh arrives: seller R0.066, buyer 33 x R0.002 + 30 x R0.0005 = R0.081,
	# so nobody is out of pocket and the network keeps just the R0.015 fee
	result = settle(tier([33.0, 0.0, 0.0], [0.0, 30.0, 0.0], charged=[0.0, 33.0, 0.0]))

	assert result.seller_credits_rand.tolist() == pytest.approx([0.066, 0.0, 0.0])
	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.081, 0.0])
	assert result.network_balance_rand() == pytest.approx(0.015)


def test_battery_energy_is_paid_at_the_non_solar_price_and_charged_to_the_buyer_at_that_price():
	# 10 Wh solar (R0.02) + 10 Wh battery (R0.03): the seller earns R0.05; the buyer pays the same R0.05 plus
	# the fee on 20 Wh received (R0.01)
	result = settle(
		tier([10.0, 0.0, 0.0], [0.0, 10.0, 0.0]), tier([10.0, 0.0, 0.0], [0.0, 10.0, 0.0])
	)

	assert result.seller_credits_rand.tolist() == pytest.approx([0.05, 0.0, 0.0])
	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.06, 0.0])


def test_a_buyer_served_only_from_solar_does_not_pay_the_battery_price():
	# buyer 1 gets 10 Wh of solar, buyer 2 gets 10 Wh of battery energy
	result = settle(
		tier([10.0, 0.0, 0.0], [0.0, 10.0, 0.0]), tier([10.0, 0.0, 0.0], [0.0, 0.0, 10.0])
	)

	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.025, 0.035])


def test_an_hour_with_no_trade_costs_and_pays_nothing():
	result = settle(tier(NOTHING, NOTHING))

	assert result.network_balance_rand() == 0.0
	assert result.buyer_debits_rand.tolist() == NOTHING


def test_applying_a_settlement_moves_the_wallets():
	wallets = WalletLedger([1.0, 1.0, 1.0])

	settle(tier([30.0, 0.0, 0.0], [0.0, 30.0, 0.0])).apply_to(wallets)

	assert wallets.balances_rand.tolist() == pytest.approx([1.06, 0.925, 1.0])


def test_the_amounts_handed_out_are_copies():
	result = settle(tier([30.0, 0.0, 0.0], [0.0, 30.0, 0.0]))

	result.seller_credits_rand[:] = 9.0
	result.buyer_debits_rand[:] = 9.0
	result.fee_rand[:] = 9.0

	assert result.seller_credits_rand.tolist() == pytest.approx([0.06, 0.0, 0.0])
	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.075, 0.0])
	assert result.fee_rand.tolist() == pytest.approx([0.0, 0.015, 0.0])


def test_after_a_real_matched_hour_the_network_keeps_only_the_fee_and_wallets_balance():
	# a matched hour with real cable loss: the money paid in equals the money paid out plus the fee
	matcher = user_example_matcher()
	trade = matcher.match([30, 30, 200, 0, 0], [0, 0, 0, 0, 0], [0, 0, 0, 50, 0])
	result = SettlementCalculator(TARIFFS).settle(trade)

	assert trade.cable_loss_watt_hours > 0.0
	assert result.network_balance_rand() == pytest.approx(result.fee_rand.sum())
	assert result.fee_rand.sum() == pytest.approx(trade.received_watt_hours.sum() * 0.0005)
