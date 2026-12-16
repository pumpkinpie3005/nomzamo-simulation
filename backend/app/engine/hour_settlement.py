"""The money of one hour of trading: who earns, who pays, and what is left with the network (D4)."""

import numpy as np


class HourSettlement:
	"""Seller credits, buyer debits and the network fee, one amount per house, in rand."""

	def __init__(self, seller_credits_rand, buyer_debits_rand, fee_rand):
		# the fee is already inside the buyer debits; it is kept so the report can show it
		self._seller_credits = np.array(seller_credits_rand, dtype=float)
		self._buyer_debits = np.array(buyer_debits_rand, dtype=float)
		self._fee = np.array(fee_rand, dtype=float)

		return

	@property
	def seller_credits_rand(self):
		# what each house earns for the energy it sent

		return self._seller_credits.copy()

	@property
	def buyer_debits_rand(self):
		# what each house pays for the energy it received, fee included

		return self._buyer_debits.copy()

	@property
	def fee_rand(self):
		# the part of each buyer's debit that is network fee

		return self._fee.copy()

	def network_balance_rand(self):
		# buyers pay for what arrives and sellers earn for what left, so the network keeps the fee and
		# pays for the energy lost on the way; a negative balance means the fee does not cover the losses

		return float(self._buyer_debits.sum() - self._seller_credits.sum())

	def apply_to(self, wallets):
		# sellers are paid first, so a house that earns and spends in one hour can use what it earned
		wallets.credit(self._seller_credits)
		wallets.debit(self._buyer_debits)

		return
