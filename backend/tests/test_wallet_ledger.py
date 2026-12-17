"""Checks the prepaid wallets with small amounts worked by hand."""

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.wallet_ledger import WalletLedger


def test_credit_and_debit_move_each_balance_by_the_amount():
	wallets = WalletLedger([10.0, 5.0])

	wallets.credit([2.0, 0.0])
	wallets.debit([1.5, 5.0])

	assert wallets.balances_rand.tolist() == [10.5, 0.0]


def test_a_house_cannot_spend_more_than_it_holds_and_nobody_is_charged_when_one_cannot():
	wallets = WalletLedger([10.0, 5.0])

	with pytest.raises(ValueError, match="more than its wallet"):
		wallets.debit([1.0, 5.01])

	assert wallets.balances_rand.tolist() == [10.0, 5.0]


def test_the_balances_handed_out_are_copies():
	wallets = WalletLedger([10.0])

	wallets.balances_rand[0] = 99.0

	assert wallets.balances_rand.tolist() == [10.0]


def test_houses_start_with_the_default_credit_unless_told_otherwise():
	assert (
		WalletLedger.for_houses(3).balances_rand.tolist()
		== [defaults.WALLET_STARTING_BALANCE_RAND] * 3
	)
	assert WalletLedger.for_houses(2, 7.0).balances_rand.tolist() == [7.0, 7.0]


def test_what_a_wallet_can_buy_depends_on_the_price():
	# R10 at R0.002 per Wh buys 5000 Wh
	assert WalletLedger([10.0, 1.0]).affordable_watt_hours(0.002).tolist() == pytest.approx(
		[5000.0, 500.0]
	)


@pytest.mark.parametrize("bad", [[[1.0]], [-1.0]])
def test_bad_starting_balances_are_refused(bad):
	with pytest.raises(ValueError, match="starting balance"):
		WalletLedger(bad)


@pytest.mark.parametrize("amounts", [[1.0], [-1.0, 0.0]])
def test_wrong_size_or_negative_amounts_are_refused(amounts):
	with pytest.raises(ValueError, match="one amount|cannot be negative"):
		WalletLedger([1.0, 1.0]).credit(amounts)


def test_a_zero_price_is_refused():
	with pytest.raises(ValueError, match="above 0"):
		WalletLedger([1.0]).affordable_watt_hours(0.0)


def test_the_ledger_does_not_change_the_array_it_was_started_from():
	start = np.array([10.0, 5.0])

	WalletLedger(start).credit([1.0, 1.0])

	assert start.tolist() == [10.0, 5.0]


def test_spending_a_wallet_to_zero_allows_a_rounding_hair_over():
	wallets = WalletLedger([1.0])

	wallets.debit([1.0 + defaults.WALLET_TOLERANCE_RAND / 2])

	assert wallets.balances_rand[0] == pytest.approx(0.0, abs=1e-11)


def test_spending_clearly_more_than_the_tolerance_is_refused():
	wallets = WalletLedger([1.0])

	with pytest.raises(ValueError, match="cannot spend more"):
		wallets.debit([1.0 + defaults.WALLET_TOLERANCE_RAND * 10])
