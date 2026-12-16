"""Checks the money of an hour against hand calculations. Prices: solar R2, battery R3, fee R0.5 per kWh."""

import pytest

from backend.app.engine.settlement_calculator import SettlementCalculator
from backend.app.engine.tariff_settings import TariffSettings
from backend.app.engine.wallet_ledger import WalletLedger

TARIFFS = TariffSettings(
	solar_rand_per_kilowatt_hour=2.0,
	non_solar_rand_per_kilowatt_hour=3.0,
	network_fee_rand_per_kilowatt_hour=0.5,
)


def settle(solar, storage, received):
	# three houses: house 0 sells, house 1 buys, house 2 does nothing unless the test says so
	return SettlementCalculator(TARIFFS).settle(solar, storage, received)


def test_a_lossless_30_wh_solar_trade_gives_the_prototype_amounts():
	# credit 30 Wh x R0.002 = R0.06, fee 30 x R0.0005 = R0.015, buyer pays R0.075
	result = settle([30.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 30.0, 0.0])

	assert result.seller_credits_rand.tolist() == pytest.approx([0.06, 0.0, 0.0])
	assert result.fee_rand.tolist() == pytest.approx([0.0, 0.015, 0.0])
	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.075, 0.0])
	assert result.network_balance_rand() == pytest.approx(0.015)


def test_the_seller_is_paid_for_what_was_sent_and_the_buyer_pays_for_what_arrived():
	# 33 Wh sent, 30 Wh arrives: seller R0.066, buyer 30 x R0.002 + R0.015 = R0.075,
	# so the network keeps R0.075 - R0.066 = R0.009 after paying for the 3 Wh lost
	result = settle([33.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 30.0, 0.0])

	assert result.seller_credits_rand.tolist() == pytest.approx([0.066, 0.0, 0.0])
	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.075, 0.0])
	assert result.network_balance_rand() == pytest.approx(0.009)


def test_battery_energy_is_paid_at_the_non_solar_price_and_buyers_pay_the_average():
	# 10 Wh solar (R0.02) + 10 Wh battery (R0.03) = R0.05 for 20 Wh, so R0.0025 per Wh;
	# the buyer pays 20 x R0.0025 + 20 x R0.0005 = R0.06
	result = settle([10.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 20.0, 0.0])

	assert result.seller_credits_rand.tolist() == pytest.approx([0.05, 0.0, 0.0])
	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.06, 0.0])


def test_two_buyers_pay_in_proportion_to_what_they_received():
	result = settle([30.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 10.0, 20.0])

	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.025, 0.05])


def test_an_hour_with_no_trade_costs_and_pays_nothing():
	result = settle([0.0] * 3, [0.0] * 3, [0.0] * 3)

	assert result.network_balance_rand() == 0.0
	assert result.buyer_debits_rand.tolist() == [0.0, 0.0, 0.0]


def test_a_fee_too_small_for_the_losses_gives_a_negative_network_balance():
	cheap = TariffSettings(
		solar_rand_per_kilowatt_hour=2.0,
		non_solar_rand_per_kilowatt_hour=3.0,
		network_fee_rand_per_kilowatt_hour=0.0,
	)

	result = SettlementCalculator(cheap).settle([33.0, 0.0], [0.0, 0.0], [0.0, 30.0])

	assert result.network_balance_rand() == pytest.approx(-0.006)


def test_applying_a_settlement_moves_the_wallets():
	wallets = WalletLedger([1.0, 1.0, 1.0])

	settle([30.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 30.0, 0.0]).apply_to(wallets)

	assert wallets.balances_rand.tolist() == pytest.approx([1.06, 0.925, 1.0])


@pytest.mark.parametrize(
	"arguments",
	[
		([1.0], [1.0, 2.0], [1.0]),
		([-1.0], [0.0], [0.0]),
		([0.0], [0.0], [-1.0]),
		([[0.0]], [[0.0]], [[0.0]]),
	],
)
def test_wrong_shapes_or_negative_energy_are_refused(arguments):
	with pytest.raises(ValueError, match="one value per house|cannot be negative"):
		SettlementCalculator(TARIFFS).settle(*arguments)


def test_the_amounts_handed_out_are_copies():
	result = settle([30.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 30.0, 0.0])

	result.seller_credits_rand[:] = 9.0
	result.buyer_debits_rand[:] = 9.0
	result.fee_rand[:] = 9.0

	assert result.seller_credits_rand.tolist() == pytest.approx([0.06, 0.0, 0.0])
	assert result.buyer_debits_rand.tolist() == pytest.approx([0.0, 0.075, 0.0])
	assert result.fee_rand.tolist() == pytest.approx([0.0, 0.015, 0.0])
