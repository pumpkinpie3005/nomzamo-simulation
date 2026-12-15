"""Expands "20% of houses have this PV and battery" into individual houses."""

import numpy as np

from backend.app.engine.apportionment import apportion
from backend.app.engine.house_population import HousePopulation


class CohortPopulationBuilder:
	"""Builds a HousePopulation from cohort shares. The same seed always gives the same village."""

	def build(self, cohort_specifications, house_count, seed):
		# no data is needed per house: only the cohort shares and a seed (assumption B1)
		self._check_inputs(cohort_specifications, house_count)

		houses_per_cohort = apportion(
			house_count, [cohort.share_percent for cohort in cohort_specifications]
		)
		cohort_index = self._mixed_cohort_numbers(houses_per_cohort, seed)

		return HousePopulation(
			cohort_names=[cohort.name for cohort in cohort_specifications],
			cohort_index=cohort_index,
			pv_rated_peak_watts=self._value_for_each_house(
				cohort_specifications, cohort_index, "pv_rated_peak_watts"
			),
			battery_capacity_watt_hours=self._value_for_each_house(
				cohort_specifications, cohort_index, "battery_capacity_watt_hours"
			),
		)

	@staticmethod
	def _check_inputs(cohort_specifications, house_count):
		# the settings classes check this too; the builder is also called on its own
		if house_count < 1:
			raise ValueError("A village needs at least one house.")

		if not cohort_specifications:
			raise ValueError("Give at least one cohort.")

		return

	@staticmethod
	def _mixed_cohort_numbers(houses_per_cohort, seed):
		# houses are shuffled so cohorts are spread through the village, not laid out in blocks
		in_blocks = np.repeat(np.arange(len(houses_per_cohort)), houses_per_cohort)

		return np.random.default_rng(seed).permutation(in_blocks)

	@staticmethod
	def _value_for_each_house(cohort_specifications, cohort_index, attribute_name):
		# look the value up once per cohort, then let array indexing copy it to every house
		per_cohort = np.array(
			[getattr(cohort, attribute_name) for cohort in cohort_specifications], dtype=float
		)

		return per_cohort[cohort_index]
