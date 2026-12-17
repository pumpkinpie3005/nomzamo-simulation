"""Checks the running totals over two hours of trading against hand sums."""

import pytest

from backend.app.engine.hour_settlement import HourSettlement
from backend.app.engine.local_trade_result import LocalTradeResult
from backend.app.engine.tier_trade import TierTrade
from backend.app.engine.trade_totals import TradeTotals

NOTHING = TierTrade.empty(3)


def hour(sent, received, cable_loss, converter_loss, credits, debits, fees):
	# house 0 sells, house 1 buys, house 2 does nothing; all in the solar tier
	trade = LocalTradeResult(
		TierTrade(sent, received, received, cable_loss, converter_loss), NOTHING
	)

	return trade, HourSettlement(credits, debits, fees)


def two_hours():
	totals = TradeTotals(3)
	totals.record_hour(
		*hour([33, 0, 0], [0, 30, 0], 3.0, 0.0, [0.066, 0, 0], [0, 0.081, 0], [0, 0.015, 0])
	)
	totals.record_hour(
		*hour([10, 0, 0], [0, 9, 0], 0.5, 0.5, [0.02, 0, 0], [0, 0.0245, 0], [0, 0.0045, 0])
	)

	return totals


def test_money_adds_up_over_hours_and_the_seller_ends_with_a_negative_bill():
	totals = two_hours()

	assert totals.net_bill_rand.tolist() == pytest.approx([-0.086, 0.1055, 0.0])


def test_the_network_keeps_only_the_fees():
	assert two_hours().network_income_rand() == pytest.approx(0.0195)


def test_energy_adds_up_and_balances_with_the_losses():
	totals = two_hours()

	assert totals.sent_watt_hours.tolist() == [43.0, 0.0, 0.0]
	assert totals.received_watt_hours.tolist() == [0.0, 39.0, 0.0]
	assert totals.cable_loss_watt_hours == pytest.approx(3.5)
	assert totals.converter_loss_watt_hours == pytest.approx(0.5)
	assert totals.balance_error_watt_hours() == pytest.approx(0.0)


def test_an_unbalanced_hour_shows_in_the_balance_error():
	totals = TradeTotals(3)
	totals.record_hour(*hour([10, 0, 0], [0, 9, 0], 0.0, 0.0, [0, 0, 0], [0, 0, 0], [0, 0, 0]))

	assert totals.balance_error_watt_hours() == pytest.approx(1.0)


def test_a_new_total_is_all_zero():
	totals = TradeTotals(2)

	assert totals.net_bill_rand.tolist() == [0.0, 0.0]
	assert totals.balance_error_watt_hours() == 0.0
	assert totals.network_income_rand() == 0.0


def test_the_arrays_handed_out_are_copies():
	totals = two_hours()

	totals.sent_watt_hours[:] = 99.0
	totals.received_watt_hours[:] = 99.0

	assert totals.sent_watt_hours.tolist() == [43.0, 0.0, 0.0]
	assert totals.received_watt_hours.tolist() == [0.0, 39.0, 0.0]
