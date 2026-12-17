"""Trades one hour so that no buyer is charged more than its prepaid wallet holds (D4a)."""

import numpy as np

from backend.app import defaults


class WalletLimitedTrader:
	"""Matches and settles, and shrinks the requests of buyers who cannot pay, until everyone can."""

	def __init__(self, matcher, settlement_calculator, max_rounds=defaults.WALLET_ROUNDS):
		# the matcher and calculator are separate classes with their own rules; this class only joins them
		self._matcher = matcher
		self._calculator = settlement_calculator
		self._max_rounds = max_rounds

		return

	def trade(self, solar_offer, storage_offer, wanted, balances_rand):
		# returns the trade and its settlement; a buyer's request is cut in proportion to what its wallet can pay
		wanted = np.array(wanted, dtype=float)
		for _ in range(self._max_rounds):
			trade, settlement = self._match_and_settle(solar_offer, storage_offer, wanted)
			over = self._cannot_pay(settlement, balances_rand)
			if not over.any():
				return trade, settlement

			wanted[over] *= (
				np.maximum(balances_rand[over], 0.0) / settlement.buyer_debits_rand[over]
			)

		return self._without_the_buyers_who_cannot_pay(
			solar_offer, storage_offer, wanted, balances_rand
		)

	@staticmethod
	def _cannot_pay(settlement, balances_rand):
		# a wallet spent to zero can hold a rounding hair below zero, which must not count as being short
		return (
			settlement.buyer_debits_rand
			> np.maximum(balances_rand, 0.0) + defaults.WALLET_TOLERANCE_RAND
		)

	def _match_and_settle(self, solar_offer, storage_offer, wanted):
		# one try: who trades, and what that costs everyone
		trade = self._matcher.match(solar_offer, storage_offer, wanted)

		return trade, self._calculator.settle(trade)

	def _without_the_buyers_who_cannot_pay(self, solar_offer, storage_offer, wanted, balances_rand):
		# the last resort after the rounds run out: those who still cannot pay buy nothing this hour
		_, settlement = self._match_and_settle(solar_offer, storage_offer, wanted)
		wanted[self._cannot_pay(settlement, balances_rand)] = 0.0

		return self._match_and_settle(solar_offer, storage_offer, wanted)
