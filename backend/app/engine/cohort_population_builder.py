"""Expands "20% of houses have this PV and battery" into individual houses."""

import numpy as np

from backend.app.engine.apportionment import apportion
from backend.app.engine.house_population import HousePopulation


class CohortPopulationBuilder:
	"""Builds a HousePopulation from cohort shares. The same seed always gives the same village."""

	FRIDGE_STREAM_KEY = (
		10  # each appliance gets its own random stream so changing one never moves the other
	)
	TV_STREAM_KEY = 11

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
			owns_fridge=self._owners_of(
				cohort_specifications,
				cohort_index,
				"fridge_ownership_percent",
				[seed, self.FRIDGE_STREAM_KEY],
			),
			owns_tv=self._owners_of(
				cohort_specifications,
				cohort_index,
				"tv_ownership_percent",
				[seed, self.TV_STREAM_KEY],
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

	def _owners_of(self, cohort_specifications, cohort_index, percent_name, stream_key):
		# one random stream per appliance; each cohort picks its owners from its own houses
		random_numbers = np.random.default_rng(stream_key)
		owns = np.zeros(cohort_index.size, dtype=bool)
		for number, cohort in enumerate(cohort_specifications):  # loops over cohorts, not houses
			houses = np.flatnonzero(cohort_index == number)
			owner_count = self._owner_count(houses.size, getattr(cohort, percent_name))
			owns[random_numbers.choice(houses, size=owner_count, replace=False)] = True

		return owns

	@staticmethod
	def _owner_count(house_count, owner_percent):
		# whole houses only; a spare half house goes to the owners because apportion breaks ties upwards
		owners_and_others = apportion(house_count, [owner_percent, 100.0 - owner_percent])

		return int(owners_and_others[0])
