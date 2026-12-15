"""The daily routines a house can follow, and how the routine slider blends them."""

import numpy as np

from backend.app import defaults

HOURS_PER_DAY = 24  # CONVENTION: a day has 24 hourly values


class RoutineLibrary:
	"""Owns the hourly energy of each routine and how often each routine happens."""

	def __init__(
		self,
		hourly_watt_hours_by_routine,
		mix_by_routine,
		typical_routine_name,
		tv_extra_watt_hours_by_routine=None,
		fridge_hourly_watt_hours=None,
	):
		# every input is checked here so a bad routine never reaches the demand calculation
		self._check(hourly_watt_hours_by_routine, mix_by_routine, typical_routine_name)
		tv_extra_watt_hours_by_routine = tv_extra_watt_hours_by_routine or self._nothing_for_each(
			hourly_watt_hours_by_routine
		)
		fridge_hourly_watt_hours = (
			fridge_hourly_watt_hours or [0.0] * HOURS_PER_DAY
		)  # no fridge load
		self._check_appliances(
			hourly_watt_hours_by_routine, tv_extra_watt_hours_by_routine, fridge_hourly_watt_hours
		)

		self._names = tuple(hourly_watt_hours_by_routine)
		self._hourly_watt_hours = np.array(
			[hourly_watt_hours_by_routine[name] for name in self._names], dtype=float
		)
		mix = np.array([mix_by_routine[name] for name in self._names], dtype=float)
		self._mix_fractions = mix / mix.sum()
		self._tv_extra_watt_hours = np.array(
			[tv_extra_watt_hours_by_routine[name] for name in self._names], dtype=float
		)
		self._fridge_hourly_watt_hours = np.array(fridge_hourly_watt_hours, dtype=float)
		self.typical_routine_name = typical_routine_name

		return

	@classmethod
	def from_defaults(cls):
		# the shapes and mix in defaults.py are placeholders until survey data replaces them

		return cls(
			defaults.ROUTINE_HOURLY_WATT_HOURS,
			defaults.ROUTINE_MIX,
			defaults.TYPICAL_ROUTINE_NAME,
			defaults.TV_EXTRA_HOURLY_WATT_HOURS,
			defaults.FRIDGE_HOURLY_WATT_HOURS,
		)

	@staticmethod
	def _nothing_for_each(hourly_watt_hours_by_routine):
		# a library built without TV numbers adds no TV load to any routine

		return {name: [0.0] * HOURS_PER_DAY for name in hourly_watt_hours_by_routine}

	@staticmethod
	def _check_appliances(hourly_watt_hours_by_routine, tv_extra_by_routine, fridge_hourly):
		# the TV extra must line up with the routines, and the fridge load needs one value per hour
		if set(tv_extra_by_routine) != set(hourly_watt_hours_by_routine):
			raise ValueError("The TV extra must list the same routine names as the routines.")

		for name, hourly in tv_extra_by_routine.items():
			if len(hourly) != HOURS_PER_DAY:
				raise ValueError(f"The TV extra for '{name}' needs {HOURS_PER_DAY} hourly values.")
			if min(hourly) < 0:
				raise ValueError(f"The TV extra for '{name}' cannot be negative.")

		if len(fridge_hourly) != HOURS_PER_DAY or min(fridge_hourly) < 0:
			raise ValueError(
				f"The fridge load needs {HOURS_PER_DAY} hourly values that are not negative."
			)

		return

	@staticmethod
	def _check(hourly_watt_hours_by_routine, mix_by_routine, typical_routine_name):
		# plain messages, because these can be edited by engineers
		for name, hourly in hourly_watt_hours_by_routine.items():
			if len(hourly) != HOURS_PER_DAY:
				raise ValueError(f"Routine '{name}' needs {HOURS_PER_DAY} hourly values.")
			if min(hourly) < 0:
				raise ValueError(f"Routine '{name}' cannot be negative.")

		if set(mix_by_routine) != set(hourly_watt_hours_by_routine):
			raise ValueError("The mix must list the same routine names as the routines.")

		if min(mix_by_routine.values()) < 0 or sum(mix_by_routine.values()) <= 0:
			raise ValueError("The mix needs values that are not negative and add up to above zero.")

		if typical_routine_name not in hourly_watt_hours_by_routine:
			raise ValueError(
				f"The typical routine '{typical_routine_name}' is not one of the routines."
			)

		return

	@property
	def names(self):
		# routine names in the order used by the matrix rows

		return self._names

	def hourly_watt_hours_matrix(self):
		# (routines, 24) copy, row i is the day shape of routine i

		return self._hourly_watt_hours.copy()

	def tv_extra_watt_hours_matrix(self):
		# (routines, 24) copy: what a TV adds on top of each routine, for houses that own one

		return self._tv_extra_watt_hours.copy()

	def fridge_hourly_watt_hours(self):
		# 24 values, a copy: what a fridge uses in each hour of the day, for houses that own one

		return self._fridge_hourly_watt_hours.copy()

	def routine_weights(self, routine_diversity):
		# slider 0: all typical. slider 1: follow the mix. In between: a straight blend of the two
		if not 0 <= routine_diversity <= 1:
			raise ValueError("The routine diversity must be between 0 and 1.")

		all_typical = np.array(
			[name == self.typical_routine_name for name in self._names], dtype=float
		)

		return (1 - routine_diversity) * all_typical + routine_diversity * self._mix_fractions
