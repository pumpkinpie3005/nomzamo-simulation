"""Turns shares into whole numbers that add up exactly (largest remainder method)."""

import numpy as np


def apportion(total, weights, at_least_one_each=False):
	# share `total` whole items between cohorts in proportion to `weights`
	weights = np.asarray(weights, dtype=float)
	_check_inputs(total, weights)

	if total == 0:
		return np.zeros(weights.size, dtype=int)

	counts = _largest_remainder(total, weights)
	if at_least_one_each:
		counts = _guarantee_one_each(counts, weights, total)

	return counts


def _check_inputs(total, weights):
	# plain messages, because a bad share reaches the user through the settings screen
	if total < 0 or np.any(weights < 0):
		raise ValueError("The total and the weights cannot be negative.")

	if total > 0 and weights.sum() <= 0:
		raise ValueError("Give at least one weight above zero to share the items between.")

	return


def _largest_remainder(total, weights):
	# give each cohort the whole part of its share, then hand the spare items to the
	# cohorts with the biggest fractional parts; ties go to the earlier cohort so results repeat
	exact = total * weights / weights.sum()
	counts = np.floor(exact).astype(int)
	spare = total - counts.sum()
	biggest_fraction_first = np.argsort(-(exact - counts), kind="stable")
	counts[biggest_fraction_first[:spare]] += 1

	return counts


def _guarantee_one_each(counts, weights, total):
	# a small cohort that rounds to zero would vanish from samples, so take one item
	# from the biggest cohort for each such cohort; impossible if items are fewer than cohorts
	if total < np.count_nonzero(weights):
		return counts

	for cohort in np.flatnonzero((weights > 0) & (counts == 0)):
		counts[counts.argmax()] -= 1
		counts[cohort] = 1

	return counts
