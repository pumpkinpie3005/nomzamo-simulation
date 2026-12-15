"""Chooses which routine each house follows on each day."""

import numpy as np

DAY_STREAM_KEY = (
	1  # CONVENTION: keeps the daily draws separate from other random draws with the same seed
)


class DailyRoutineSampler:
	"""Picks a routine per house per day. A day's choices depend only on the seed and the day number."""

	def __init__(self, routine_library, routine_diversity, seed):
		# the slider is turned into probabilities once, here, so a bad slider fails immediately
		if seed < 0:
			raise ValueError("The seed cannot be negative.")

		self._routine_weights = routine_library.routine_weights(routine_diversity)
		self._seed = seed

		return

	def sample_day(self, house_count, day_number):
		# a fresh generator per day, so asking for day 5 gives the same answer
		# whether or not days 0 to 4 were asked for first (long runs are cut into chunks of days)
		day_random_numbers = np.random.default_rng([self._seed, DAY_STREAM_KEY, day_number])

		return day_random_numbers.choice(
			self._routine_weights.size, size=house_count, p=self._routine_weights
		)
