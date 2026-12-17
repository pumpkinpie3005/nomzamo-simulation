"""Prepaid credit for every house, in rand (D4)."""

import numpy as np

from backend.app import defaults


class WalletLedger:
	"""A balance per house. Prepaid means a balance never goes below zero."""

	def __init__(self, starting_balances_rand):
		# one starting balance per house, none below zero
		balances = np.array(starting_balances_rand, dtype=float)
		if balances.ndim != 1 or np.any(balances < 0):
			raise ValueError("Wallets need one starting balance per house, none below zero.")

		self._balances = balances

		return

	@classmethod
	def for_houses(cls, house_count, starting_balance_rand=defaults.WALLET_STARTING_BALANCE_RAND):
		# every house starts with the same credit unless the caller says otherwise

		return cls(np.full(house_count, starting_balance_rand))

	@property
	def balances_rand(self):
		# a copy, so a caller cannot change a balance without a credit or a debit

		return self._balances.copy()

	def credit(self, amounts_rand):
		# money earned, one amount per house
		self._balances += self._checked(amounts_rand)

		return

	def debit(self, amounts_rand):
		# money spent; a house cannot spend more than it holds, so nothing is changed if any would
		amounts = self._checked(amounts_rand)
		if np.any(amounts > self._balances + defaults.WALLET_TOLERANCE_RAND):
			raise ValueError("A house cannot spend more than its wallet holds.")

		self._balances -= amounts

		return

	def affordable_watt_hours(self, rand_per_watt_hour):
		# the most energy each house can pay for at a price, so wanted energy can be held to its means
		if rand_per_watt_hour <= 0:
			raise ValueError("The price must be above 0 to work out what a wallet can buy.")

		return self._balances / rand_per_watt_hour

	def _checked(self, amounts_rand):
		# one non-negative amount per house, otherwise the arrays would silently misalign
		amounts = np.asarray(amounts_rand, dtype=float)
		if amounts.shape != self._balances.shape:
			raise ValueError("Give one amount per house.")

		if np.any(amounts < 0):
			raise ValueError("An amount of money cannot be negative.")

		return amounts
