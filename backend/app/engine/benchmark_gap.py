"""How far the simple selling rules are from the ideal controller, in unmet demand (T21)."""

import numpy as np


class BenchmarkGap:
	"""Three totals of unmet demand per house: standing alone, with the rules, and with perfect foresight."""

	def __init__(self, standalone_unmet_watt_hours, rules_unmet_watt_hours, ideal_unmet_watt_hours):
		# one number per house, over the whole run
		self._standalone = np.array(standalone_unmet_watt_hours, dtype=float)
		self._rules = np.array(rules_unmet_watt_hours, dtype=float)
		self._ideal = np.array(ideal_unmet_watt_hours, dtype=float)

		return

	def gap_watt_hours(self):
		# unmet demand the rules leave that perfect foresight would have served

		return float(self._rules.sum() - self._ideal.sum())

	def improvement_possible_watt_hours(self):
		# the most that trading could save over standing alone, according to the ideal controller

		return float(self._standalone.sum() - self._ideal.sum())

	def improvement_achieved_watt_hours(self):
		# what the rules actually save over standing alone

		return float(self._standalone.sum() - self._rules.sum())

	def share_of_ideal_achieved(self):
		# 1 means the rules are as good as perfect foresight; 0 means they save nothing; 1 if nothing could be saved
		possible = self.improvement_possible_watt_hours()
		if possible <= 0:
			return 1.0

		return self.improvement_achieved_watt_hours() / possible
