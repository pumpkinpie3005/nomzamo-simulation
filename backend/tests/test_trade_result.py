"""Checks the trade result's balance check and that its arrays are protected."""

import pytest

from backend.app.engine.trade_result import TradeResult


def test_the_balance_error_is_zero_when_every_watt_hour_is_accounted_for():
	# 100 sent = 80 received + 15 in cables + 5 in converters
	result = TradeResult([100.0, 0.0], [0.0, 80.0], 15.0, 5.0)

	assert result.balance_error_watt_hours() == pytest.approx(0.0)


def test_energy_that_goes_missing_shows_as_a_balance_error():
	assert TradeResult([100.0, 0.0], [0.0, 80.0], 10.0, 5.0).balance_error_watt_hours() == 5.0


def test_the_arrays_handed_out_are_copies():
	result = TradeResult([100.0, 0.0], [0.0, 80.0], 15.0, 5.0)

	result.sent_watt_hours[:] = 0.0
	result.received_watt_hours[:] = 0.0

	assert result.sent_watt_hours.tolist() == [100.0, 0.0]
	assert result.received_watt_hours.tolist() == [0.0, 80.0]
