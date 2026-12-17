"""Checks the small result classes of the local-first matcher."""

import pytest

from backend.app.engine.local_trade_result import LocalTradeResult
from backend.app.engine.tier_trade import TierTrade


def tier(sent, received, cable, converter, charged=None):
	return TierTrade(sent, received, charged or received, cable, converter)


def test_a_tier_balances_when_sent_equals_received_plus_both_losses():
	# 100 sent = 80 received + 15 in cables + 5 in converters
	assert tier([100.0, 0.0], [0.0, 80.0], 15.0, 5.0).balance_error_watt_hours() == pytest.approx(
		0.0
	)


def test_missing_energy_shows_as_a_balance_error():
	assert tier([100.0, 0.0], [0.0, 80.0], 10.0, 5.0).balance_error_watt_hours() == 5.0


def test_an_empty_tier_has_nothing_in_it():
	empty = TierTrade.empty(3)

	assert empty.sent_watt_hours.tolist() == [0.0, 0.0, 0.0]
	assert empty.balance_error_watt_hours() == 0.0


def test_the_arrays_handed_out_are_copies():
	trade = tier([100.0, 0.0], [0.0, 80.0], 15.0, 5.0)

	trade.sent_watt_hours[:] = 0.0
	trade.received_watt_hours[:] = 0.0
	trade.sent_for_buyers_watt_hours[:] = 0.0

	assert trade.sent_watt_hours.tolist() == [100.0, 0.0]
	assert trade.received_watt_hours.tolist() == [0.0, 80.0]
	assert trade.sent_for_buyers_watt_hours.tolist() == [0.0, 80.0]


def test_the_result_adds_the_two_tiers_together():
	result = LocalTradeResult(
		tier([100.0, 0.0], [0.0, 80.0], 15.0, 5.0), tier([20.0, 0.0], [0.0, 16.0], 3.0, 1.0)
	)

	assert result.sent_watt_hours.tolist() == [120.0, 0.0]
	assert result.received_watt_hours.tolist() == [0.0, 96.0]
	assert result.cable_loss_watt_hours == 18.0
	assert result.converter_loss_watt_hours == 6.0
	assert result.balance_error_watt_hours() == pytest.approx(0.0)
	assert result.total_traded_watt_hours() == 96.0
