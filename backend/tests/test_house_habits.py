"""Checks that each house has its own long-run habits, on top of day-to-day variation (assumption B15)."""

import time

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.daily_routine_sampler import DailyRoutineSampler
from backend.app.engine.routine_library import RoutineLibrary

LIBRARY = RoutineLibrary.from_defaults()
ROUTINE_COUNT = len(LIBRARY.names)
DAYS = 200


def make_sampler(routine_diversity=1.0, seed=1, **settings):
	return DailyRoutineSampler(LIBRARY, routine_diversity, seed, **settings)


def share_of_days_per_house(sampler, house_count, routine_number):
	# (houses,) fraction of the days on which each house followed the given routine
	days = np.array([sampler.sample_day(house_count, day) for day in range(DAYS)])

	return (days == routine_number).mean(axis=0)


def test_habit_weights_are_one_row_per_house_that_add_up_to_one():
	weights = make_sampler().habit_weights(50)

	assert weights.shape == (50, ROUTINE_COUNT)
	assert (weights >= 0).all()
	assert np.allclose(weights.sum(axis=1), 1.0)


def test_with_the_slider_at_zero_every_house_has_the_typical_habit_only():
	weights = make_sampler(routine_diversity=0.0).habit_weights(30)

	assert (weights == LIBRARY.routine_weights(0.0)).all()


def test_with_the_slider_at_one_houses_have_different_habits():
	weights = make_sampler(routine_diversity=1.0).habit_weights(200)

	assert weights.std(axis=0).min() > 0.05


def test_the_village_average_habit_still_follows_the_mix():
	weights = make_sampler(routine_diversity=1.0).habit_weights(5000)

	assert np.allclose(weights.mean(axis=0), LIBRARY.routine_weights(1.0), atol=0.01)


def test_a_middle_slider_gives_habits_between_all_typical_and_the_full_spread():
	spread_at = lambda slider: make_sampler(routine_diversity=slider).habit_weights(500).std(axis=0)

	assert (spread_at(0.5) > 0).all()
	assert (spread_at(0.5) < spread_at(1.0)).all()


def test_houses_differ_in_how_often_they_follow_a_routine_over_a_long_run():
	early_bed_number = LIBRARY.names.index("early_bed")
	shares = share_of_days_per_house(make_sampler(), 100, early_bed_number)

	assert shares.std() > 0.05


def test_a_higher_habit_concentration_pulls_every_house_closer_to_the_mix():
	loose = make_sampler(habit_concentration=1.0).habit_weights(500).std(axis=0)
	tight = make_sampler(habit_concentration=50.0).habit_weights(500).std(axis=0)

	assert (tight < loose / 2).all()


def test_the_same_seed_gives_the_same_habits_and_a_new_seed_gives_new_ones():
	assert (make_sampler(seed=3).habit_weights(40) == make_sampler(seed=3).habit_weights(40)).all()
	assert not (
		make_sampler(seed=3).habit_weights(40) == make_sampler(seed=4).habit_weights(40)
	).all()


def test_a_house_keeps_its_habits_whatever_the_village_size():
	small = make_sampler().habit_weights(20)
	large = make_sampler().habit_weights(200)

	assert (large[:20] == small).all()


def test_the_default_habit_concentration_comes_from_the_defaults_file():
	same_as_default = make_sampler(habit_concentration=defaults.HABIT_CONCENTRATION)

	assert (same_as_default.habit_weights(30) == make_sampler().habit_weights(30)).all()


@pytest.mark.parametrize("bad_concentration", [0.0, -1.0])
def test_a_habit_concentration_of_zero_or_less_is_refused(bad_concentration):
	with pytest.raises(ValueError, match="habit concentration"):
		make_sampler(habit_concentration=bad_concentration)


def test_a_big_village_for_a_month_is_still_fast():
	sampler = make_sampler()
	started = time.perf_counter()
	for day in range(30):
		sampler.sample_day(100_000, day)

	assert time.perf_counter() - started < 3.0
