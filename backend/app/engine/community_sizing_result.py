"""What linking the cohorts saves in equipment, compared with upgrading each cohort on its own (D13)."""

import numpy as np


class CommunitySizingResult:
	"""Sizes and yearly costs for one house of each cohort, with the standalone answer beside them."""

	def __init__(
		self, house_counts, linked_sizes, linked_costs_rand, standalone_sizes, standalone_costs_rand
	):
		# sizes are (panel watts, battery watt-hours) arrays, one entry per cohort; costs are per house per year
		self._counts = np.array(house_counts, dtype=float)
		self._linked_sizes = tuple(np.array(part, dtype=float) for part in linked_sizes)
		self._linked_costs = np.array(linked_costs_rand, dtype=float)
		self._standalone_sizes = tuple(np.array(part, dtype=float) for part in standalone_sizes)
		self._standalone_costs = np.array(standalone_costs_rand, dtype=float)

		return

	@property
	def linked_panel_watts(self):
		# panel for one house of each cohort when the cohorts are linked

		return self._linked_sizes[0].copy()

	@property
	def linked_battery_watt_hours(self):
		# battery for one house of each cohort when the cohorts are linked

		return self._linked_sizes[1].copy()

	@property
	def standalone_panel_watts(self):
		# panel for one house of each cohort when every house stands alone

		return self._standalone_sizes[0].copy()

	@property
	def standalone_battery_watt_hours(self):
		# battery for one house of each cohort when every house stands alone

		return self._standalone_sizes[1].copy()

	def linked_cost_rand(self):
		# yearly equipment cost of the whole village when linked, without the cables

		return float((self._counts * self._linked_costs).sum())

	def standalone_cost_rand(self):
		# yearly equipment cost of the whole village when every house stands alone

		return float((self._counts * self._standalone_costs).sum())

	def saving_rand(self):
		# what linking saves in equipment each year; the cables must cost less than this for linking to pay

		return self.standalone_cost_rand() - self.linked_cost_rand()

	def saving_share(self):
		# the saving as a share of the standalone cost

		standalone = self.standalone_cost_rand()

		return self.saving_rand() / standalone if standalone > 0 else 0.0
