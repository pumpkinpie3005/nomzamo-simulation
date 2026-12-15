"""Checks the daily routine choice: some days a house watches TV late, other days it sleeps early."""

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.daily_routine_sampler import DailyRoutineSampler
from backend.app.engine.routine_library import RoutineLibrary

LIBRARY = RoutineLibrary.from_defaults()
TYPICAL = LIBRARY.names.index("typical")


def make_sampler(routine_diversity, seed=1):
	return DailyRoutineSampler(LIBRARY, routine_diversity, seed)


def test_with_the_slider_at_zero_every_house_follows_the_typical_routine_every_day():
	sampler = make_sampler(0.0)

	for day in range(10):
		assert set(sampler.sample_day(1000, day).tolist()) == {TYPICAL}


def test_with_the_slider_at_one_routines_follow_the_mix():
	# 50000 house-days are enough for the shares to settle within a percentage point
	routines = make_sampler(1.0).sample_day(50_000, day_number=3)
	shares = np.bincount(routines, minlength=len(LIBRARY.names)) / routines.size

	for name, share in zip(LIBRARY.names, shares):
		assert share == pytest.approx(defaults.ROUTINE_MIX[name], abs=0.01)


def test_there_is_one_routine_number_per_house():
	routines = make_sampler(0.5).sample_day(250, day_number=0)

	assert routines.shape == (250,)
	assert routines.min() >= 0
	assert routines.max() < len(LIBRARY.names)


def test_the_same_seed_and_day_give_the_same_choices():
	assert (
		make_sampler(0.5, seed=9).sample_day(500, 4).tolist()
		== make_sampler(0.5, seed=9).sample_day(500, 4).tolist()
	)


def test_a_different_seed_gives_different_choices():
	assert (
		make_sampler(0.5, seed=1).sample_day(500, 4).tolist()
		!= make_sampler(0.5, seed=2).sample_day(500, 4).tolist()
	)


def test_the_same_house_behaves_differently_on_different_days():
	# the point of the model: behaviour changes from one day to the next
	sampler = make_sampler(0.5)
	changed_share = np.mean(sampler.sample_day(2000, 0) != sampler.sample_day(2000, 1))

	assert changed_share > 0.2


def test_a_day_does_not_depend_on_which_days_were_asked_for_before():
	# needed so a long run can be cut into chunks of days without changing the answer
	fresh = make_sampler(0.7).sample_day(300, day_number=5)
	sampler = make_sampler(0.7)
	for day in range(5):
		sampler.sample_day(300, day)

	assert sampler.sample_day(300, day_number=5).tolist() == fresh.tolist()


def test_a_slider_outside_zero_to_one_is_rejected():
	with pytest.raises(ValueError, match="between 0 and 1"):
		make_sampler(1.2)


def test_a_negative_seed_is_rejected():
	with pytest.raises(ValueError, match="seed"):
		make_sampler(0.5, seed=-1)
