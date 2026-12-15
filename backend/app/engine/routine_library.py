"""The daily routines a house can follow, and how the routine slider blends them."""

import numpy as np

from backend.app import defaults

HOURS_PER_DAY = 24  # CONVENTION: a day has 24 hourly values


class RoutineLibrary:
	"""Owns the hourly energy of each routine and how often each routine happens."""

	def __init__(self, hourly_watt_hours_by_routine, mix_by_routine, typical_routine_name):
		# every input is checked here so a bad routine never reaches the demand calculation
		self._check(hourly_watt_hours_by_routine, mix_by_routine, typical_routine_name)

		self._names = tuple(hourly_watt_hours_by_routine)
		self._hourly_watt_hours = np.array(
			[hourly_watt_hours_by_routine[name] for name in self._names], dtype=float
		)
		mix = np.array([mix_by_routine[name] for name in self._names], dtype=float)
		self._mix_fractions = mix / mix.sum()
		self.typical_routine_name = typical_routine_name

		return

	@classmethod
	def from_defaults(cls):
		# the shapes and mix in defaults.py are placeholders until survey data replaces them

		return cls(
			defaults.ROUTINE_HOURLY_WATT_HOURS, defaults.ROUTINE_MIX, defaults.TYPICAL_ROUTINE_NAME
		)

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

	def routine_weights(self, routine_diversity):
		# slider 0: all typical. slider 1: follow the mix. In between: a straight blend of the two
		if not 0 <= routine_diversity <= 1:
			raise ValueError("The routine diversity must be between 0 and 1.")

		all_typical = np.array(
			[name == self.typical_routine_name for name in self._names], dtype=float
		)

		return (1 - routine_diversity) * all_typical + routine_diversity * self._mix_fractions
