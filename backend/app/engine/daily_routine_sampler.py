"""Chooses which routine each house follows on each day, from that house's own habits."""

import numpy as np

from backend.app import defaults

DAY_STREAM_KEY = (
	1  # CONVENTION: keeps the daily draws separate from other random draws with the same seed
)
HABIT_STREAM_KEY = 2  # CONVENTION: the long-run habits of each house have their own random stream


class DailyRoutineSampler:
	"""Gives each house habits, then picks a routine per house per day from those habits.

	A day's choices depend only on the seed and the day number (assumptions B11 and B15).
	"""

	def __init__(
		self,
		routine_library,
		routine_diversity,
		seed,
		habit_concentration=defaults.HABIT_CONCENTRATION,
	):
		# the slider is turned into probabilities once, here, so a bad slider fails immediately
		if seed < 0:
			raise ValueError("The seed cannot be negative.")

		if habit_concentration <= 0:
			raise ValueError("The habit concentration must be above zero.")

		self._typical_weights = routine_library.routine_weights(0.0)  # slider 0: everyone typical
		self._mix_weights = routine_library.routine_weights(1.0)  # slider 1: the village mix
		self._routine_diversity = routine_diversity
		self._habit_concentration = habit_concentration
		self._seed = seed
		self._cached_house_count = None  # habits are drawn once per village size, not once per day
		self._cached_cumulative_weights = None
		routine_library.routine_weights(routine_diversity)  # refuses a slider outside 0 to 1

		return

	def habit_weights(self, house_count):
		# (houses, routines): how likely each house is to follow each routine on any day;
		# a house's habits are its own, so the first houses are the same in a bigger village
		random_numbers = np.random.default_rng([self._seed, HABIT_STREAM_KEY])
		gamma_draws = random_numbers.gamma(
			self._habit_concentration * self._mix_weights,
			size=(house_count, self._mix_weights.size),
		)
		own_habits = gamma_draws / gamma_draws.sum(
			axis=1, keepdims=True
		)  # a Dirichlet draw around the mix

		return (
			1 - self._routine_diversity
		) * self._typical_weights + self._routine_diversity * own_habits

	def sample_day(self, house_count, day_number):
		# a fresh generator per day, so asking for day 5 gives the same answer
		# whether or not days 0 to 4 were asked for first (long runs are cut into chunks of days)
		day_random_numbers = np.random.default_rng([self._seed, DAY_STREAM_KEY, day_number])
		cumulative_weights = self._cumulative_habits(house_count)
		one_number_per_house = day_random_numbers.random(house_count)
		routine_numbers = (one_number_per_house[:, None] >= cumulative_weights).sum(axis=1)

		return np.minimum(
			routine_numbers, cumulative_weights.shape[1] - 1
		)  # guards rounding at 1.0

	def _cumulative_habits(self, house_count):
		# running totals of each house's habits, kept so a long run does not redraw them every day
		if self._cached_house_count != house_count:
			self._cached_cumulative_weights = np.cumsum(self.habit_weights(house_count), axis=1)
			self._cached_house_count = house_count

		return self._cached_cumulative_weights
