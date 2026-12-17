"""Which houses are worse off than standalone, on money and on service, kept as two separate checks (D7)."""

import numpy as np


class HarmReport:
	"""Each check is a yes or no per house; no rand price is put on unserved energy."""

	def __init__(self, worse_on_money, worse_on_service):
		# both are boolean arrays with one entry per house
		self._worse_on_money = np.array(worse_on_money, dtype=bool)
		self._worse_on_service = np.array(worse_on_service, dtype=bool)

		return

	@property
	def worse_on_money(self):
		# houses that pay a net bill and were not served better than alone

		return self._worse_on_money.copy()

	@property
	def worse_on_service(self):
		# houses with more unmet demand than their standalone twin

		return self._worse_on_service.copy()

	@property
	def worse_off(self):
		# a house is worse off if either check says so

		return self._worse_on_money | self._worse_on_service

	def worse_off_count(self):
		# how many houses are worse off on either check

		return int(self.worse_off.sum())

	def no_house_worse_off(self):
		# true only when both checks pass for every house

		return self.worse_off_count() == 0
