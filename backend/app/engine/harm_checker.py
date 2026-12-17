"""Compares each house with its standalone twin (D6, D7)."""

import numpy as np

from backend.app import defaults
from backend.app.engine.harm_report import HarmReport


class HarmChecker:
	"""A house standing alone pays nothing, so a net bill above zero is harm unless its service improved."""

	def __init__(
		self,
		money_tolerance_rand=defaults.HARM_MONEY_RAND,
		service_tolerance_watt_hours=defaults.HARM_SERVICE_WH,
	):
		# tolerances stop rounding noise from being reported as harm
		self._money_tolerance = money_tolerance_rand
		self._service_tolerance = service_tolerance_watt_hours

		return

	def check(self, net_bill_rand, unmet_watt_hours, standalone_unmet_watt_hours):
		# one number per house for each argument; unmet demand is over the whole run
		bill = np.asarray(net_bill_rand, dtype=float)
		unmet = np.asarray(unmet_watt_hours, dtype=float)
		alone = np.asarray(standalone_unmet_watt_hours, dtype=float)
		if not bill.shape == unmet.shape == alone.shape or bill.ndim != 1:
			raise ValueError(
				"Give one net bill, one unmet demand and one standalone unmet demand per house."
			)

		worse_service = unmet - alone > self._service_tolerance
		better_service = alone - unmet > self._service_tolerance
		worse_money = (bill > self._money_tolerance) & ~better_service

		return HarmReport(worse_money, worse_service)
