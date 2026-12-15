"""Checks the rounding rule that turns shares into whole houses (largest remainder method)."""

import numpy as np
import pytest

from backend.app.engine.apportionment import apportion


def test_even_shares_split_exactly():
	assert apportion(400, [60.0, 40.0]).tolist() == [240, 160]


def test_leftover_house_goes_to_the_largest_fractional_part():
	# 10 houses at 33.33 / 33.33 / 33.34 give 3.333, 3.333, 3.334; the spare house goes to the last
	assert apportion(10, [33.33, 33.33, 33.34]).tolist() == [3, 3, 4]


def test_a_tie_goes_to_the_earlier_cohort_so_results_repeat():
	# exact shares 5, 2.5, 2.5: the spare house goes to the first of the tied cohorts
	assert apportion(10, [50.0, 25.0, 25.0]).tolist() == [5, 3, 2]


def test_the_result_always_adds_up_to_the_total():
	random_numbers = np.random.default_rng(seed=4)

	for _ in range(300):
		weights = random_numbers.uniform(0.01, 100.0, size=random_numbers.integers(1, 8))
		total = int(random_numbers.integers(0, 3000))
		assert apportion(total, weights).sum() == total


def test_a_total_of_zero_gives_zero_everywhere():
	assert apportion(0, [50.0, 50.0]).tolist() == [0, 0]


def test_shares_do_not_have_to_add_to_one_hundred():
	# only the proportions matter: 1 : 3 of 8 houses
	assert apportion(8, [1.0, 3.0]).tolist() == [2, 6]


def test_every_cohort_with_weight_can_be_guaranteed_one():
	# 98% / 2% of 10 would round to 10 / 0; the guarantee gives the small cohort one
	assert apportion(10, [98.0, 2.0], at_least_one_each=True).tolist() == [9, 1]


def test_a_cohort_with_no_weight_gets_none_even_when_one_each_is_guaranteed():
	assert apportion(10, [90.0, 0.0, 10.0], at_least_one_each=True).tolist() == [9, 0, 1]


def test_the_guarantee_is_dropped_when_there_are_fewer_items_than_cohorts():
	assert apportion(1, [50.0, 50.0], at_least_one_each=True).sum() == 1


def test_negative_weights_are_rejected():
	with pytest.raises(ValueError, match="cannot be negative"):
		apportion(10, [60.0, -1.0])


def test_all_zero_weights_are_rejected_when_there_is_something_to_share():
	with pytest.raises(ValueError, match="at least one weight"):
		apportion(10, [0.0, 0.0])


def test_a_negative_total_is_rejected():
	with pytest.raises(ValueError, match="cannot be negative"):
		apportion(-1, [1.0])
