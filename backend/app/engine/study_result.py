"""Everything one community study produced, with the comparison against standalone worked out on request."""

import numpy as np

from backend.app.engine.harm_checker import HarmChecker


class StudyResult:
	"""Holds the parts; each part keeps its own rules (D7)."""

	def __init__(self, dispatch, totals, wallets, standalone_unmet_watt_hours):
		# dispatch is the DispatchResult of the networked run; the standalone unmet demand is per house over the run
		self.dispatch = dispatch
		self.totals = totals
		self.wallets = wallets
		self._standalone_unmet = np.array(standalone_unmet_watt_hours, dtype=float)

		return

	@property
	def standalone_unmet_watt_hours(self):
		# demand each house would have left unmet with no network

		return self._standalone_unmet.copy()

	@property
	def unmet_watt_hours(self):
		# demand each house really left unmet in the networked run

		return self.dispatch.total_watt_hours("unmet_demand_watt_hours")

	def harm_report(self, checker=None):
		# the two D7 checks for every house; a custom checker can carry other tolerances
		checker = checker if checker is not None else HarmChecker()

		return checker.check(
			self.totals.net_bill_rand, self.unmet_watt_hours, self._standalone_unmet
		)

	def unmet_demand_saved_watt_hours(self):
		# how much more demand the village served than if every house had stood alone

		return float(self._standalone_unmet.sum() - self.unmet_watt_hours.sum())
