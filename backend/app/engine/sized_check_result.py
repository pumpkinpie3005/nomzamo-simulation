"""What the hour-by-hour check of the sized village found: service, harm, trade and losses (T27d, D17)."""

import numpy as np

from backend.app import defaults


class SizedCheckResult:
	"""Wraps a StudyResult with the questions an engineer asks of it. Totals always cover every house."""

	def __init__(
		self, study_result, population, allowed_unmet_fraction, tolerance=defaults.SIZING_TOLERANCE
	):
		# the tolerance is a share of demand, so rounding noise does not flag a house that just meets the target
		self._result = study_result
		self._population = population
		self._allowed = allowed_unmet_fraction
		self._tolerance = tolerance

		return

	@property
	def study_result(self):
		# the full result, for the Excel report and the answer page

		return self._result

	@property
	def population(self):
		# the village with its sized equipment

		return self._population

	def unmet_fraction_by_house(self):
		# unmet demand as a share of each house's demand; a house with no demand has no unmet share
		demand = self._result.dispatch.total_watt_hours("demand_watt_hours")
		unmet = self._result.unmet_watt_hours
		# a house with no demand has no unmet demand either, so dividing by one gives zero
		safe_demand = np.where(demand > 0, demand, 1.0)

		return unmet / safe_demand

	def houses_meeting_target(self):
		# how many houses keep their unmet share within the allowed share

		return int((self.unmet_fraction_by_house() <= self._allowed + self._tolerance).sum())

	def unmet_fraction_by_cohort(self):
		# the share of each cohort's demand that went unserved, as a dictionary of name to share
		demand = self._result.dispatch.total_watt_hours("demand_watt_hours")
		unmet = self._result.unmet_watt_hours
		shares = {}
		for name in self._population.cohort_names:
			members = self._population.houses_in_cohort(name)
			total = float(demand[members].sum())
			shares[name] = float(unmet[members].sum()) / total if total > 0 else 0.0

		return shares

	def cohorts_meeting_target(self):
		# true for each cohort whose unmet share is inside the allowed share

		return {
			name: share <= self._allowed + self._tolerance
			for name, share in self.unmet_fraction_by_cohort().items()
		}

	def harm_report(self):
		# the two no-house-worse-off checks of D7

		return self._result.harm_report()

	def energy_sold_watt_hours(self):
		# all energy sold over the network, measured at the sellers' terminals

		return float(self._result.totals.sent_watt_hours.sum())

	def cable_loss_watt_hours(self):
		# energy lost as heat in the cables over the run

		return float(self._result.totals.cable_loss_watt_hours)

	def balance_error_watt_hours(self):
		# how far the money and energy books are from balancing; it should be zero

		return float(self._result.totals.balance_error_watt_hours())
