"""Every house of a village held as arrays, and the questions asked about them."""

import numpy as np

from backend.app.engine.apportionment import apportion
from backend.app.engine.battery_fleet import BatteryFleet
from backend.app.engine.pv_fleet import PvFleet


class HousePopulation:
	"""Owns who lives where: each house's cohort, panel rating and battery capacity."""

	def __init__(
		self,
		cohort_names,
		cohort_index,
		pv_rated_peak_watts,
		battery_capacity_watt_hours,
		owns_fridge=None,
		owns_tv=None,
	):
		# copy everything so nothing outside can change the population behind its back
		self._cohort_names = tuple(cohort_names)
		self._cohort_index = np.array(cohort_index, dtype=int)
		self._pv_rated_peak_watts = np.array(pv_rated_peak_watts, dtype=float)
		self._battery_capacity_watt_hours = np.array(battery_capacity_watt_hours, dtype=float)
		self._owns_fridge = self._ownership_or_nobody(owns_fridge)
		self._owns_tv = self._ownership_or_nobody(owns_tv)
		self._check_consistency()

		return

	def _ownership_or_nobody(self, owns_appliance):
		# when ownership is not given, no house owns the appliance
		if owns_appliance is None:
			return np.zeros(self._cohort_index.size, dtype=bool)

		return np.array(owns_appliance, dtype=bool)

	def _check_consistency(self):
		# arrays of different lengths would pair a house with another house's equipment
		lengths = {
			self._cohort_index.size,
			self._pv_rated_peak_watts.size,
			self._battery_capacity_watt_hours.size,
			self._owns_fridge.size,
			self._owns_tv.size,
		}
		if len(lengths) != 1:
			raise ValueError(
				"Every house needs a cohort, a panel rating and a battery: use the same number of houses."
			)

		if self._cohort_index.size and (
			self._cohort_index.min() < 0 or self._cohort_index.max() >= len(self._cohort_names)
		):
			raise ValueError("A cohort number outside the list of cohort names was found.")

		return

	@property
	def count(self):
		# number of houses in the village

		return self._cohort_index.size

	@property
	def cohort_names(self):
		# names in the order the cohort numbers refer to

		return self._cohort_names

	@property
	def owns_fridge(self):
		# a copy: True for each house that owns a fridge

		return self._owns_fridge.copy()

	@property
	def owns_tv(self):
		# a copy: True for each house that owns a TV

		return self._owns_tv.copy()

	def count_with_fridge(self):
		# how many houses have a fridge

		return int(self._owns_fridge.sum())

	def count_with_tv(self):
		# how many houses have a TV

		return int(self._owns_tv.sum())

	@property
	def cohort_index(self):
		# a copy: house i belongs to cohort_names[cohort_index[i]]

		return self._cohort_index.copy()

	def houses_in_cohort(self, cohort_name):
		# positions of the houses in one cohort
		if cohort_name not in self._cohort_names:
			raise ValueError(f"There is no cohort called '{cohort_name}'.")

		return np.flatnonzero(self._cohort_index == self._cohort_names.index(cohort_name))

	def count_in_cohort(self, cohort_name):
		# how many houses a cohort ended up with after rounding

		return int(self.houses_in_cohort(cohort_name).size)

	def cohort_names_without_houses(self):
		# a cohort whose share rounded to zero houses, so the screen can warn about it

		return tuple(name for name in self._cohort_names if self.count_in_cohort(name) == 0)

	def with_equipment(self, cohort_names, panel_watts, battery_watt_hours):
		# a new population in which every house of each named cohort has that panel and that battery;
		# houses of cohorts not named keep what they had, and this population is not changed
		panels = self._pv_rated_peak_watts.copy()
		batteries = self._battery_capacity_watt_hours.copy()
		for name, panel, battery in zip(cohort_names, panel_watts, battery_watt_hours, strict=True):
			members = self.houses_in_cohort(name)
			panels[members] = panel
			batteries[members] = battery

		return HousePopulation(
			self._cohort_names,
			self._cohort_index,
			panels,
			batteries,
			self._owns_fridge,
			self._owns_tv,
		)

	def pv_fleet(self):
		# a new fleet each call, so runs never share state

		return PvFleet(self._pv_rated_peak_watts)

	def battery_fleet(self, **battery_settings):
		# a new fleet each call, so one run's battery charge never leaks into the next

		return BatteryFleet(self._battery_capacity_watt_hours, **battery_settings)

	def select_sample(self, sample_size, seed):
		# houses to record hour by hour: spread over cohorts in proportion, none missed, sorted
		if sample_size < 1:
			raise ValueError("A sample must hold at least 1 house.")

		if sample_size >= self.count:
			return np.arange(self.count)

		cohort_sizes = np.bincount(self._cohort_index, minlength=len(self._cohort_names))
		per_cohort = apportion(sample_size, cohort_sizes, at_least_one_each=True)
		random_numbers = np.random.default_rng(seed)

		return np.sort(np.concatenate(self._draw_from_each_cohort(per_cohort, random_numbers)))

	def _draw_from_each_cohort(self, per_cohort, random_numbers):
		# one random draw per cohort; the loop runs over cohorts (a handful), not houses
		draws = []
		for cohort_number, wanted in enumerate(per_cohort):
			houses = np.flatnonzero(self._cohort_index == cohort_number)
			draws.append(random_numbers.choice(houses, size=wanted, replace=False))

		return draws
