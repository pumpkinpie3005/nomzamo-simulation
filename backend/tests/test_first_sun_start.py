"""Checks that a run starts at the first sunny hour of any house."""

import numpy as np
import pytest

from backend.app.engine.first_sun_start import FirstSunStart

SUN = np.array([[0.0, 0.0], [0.0, 0.0], [0.0, 0.1], [0.3, 0.4], [0.0, 0.0]])
DEMAND = np.arange(10.0).reshape(5, 2)


def test_the_first_hour_is_the_first_one_where_any_house_has_sun():
	assert FirstSunStart().first_hour(SUN) == 2


def test_both_arrays_lose_the_same_leading_hours():
	demand, sun, cut = FirstSunStart().trimmed(DEMAND, SUN)

	assert cut == 2
	assert demand.tolist() == DEMAND[2:].tolist()
	assert sun.tolist() == SUN[2:].tolist()


def test_a_run_that_already_starts_in_the_sun_is_not_cut():
	_, _, cut = FirstSunStart().trimmed(DEMAND, np.ones((5, 2)))

	assert cut == 0


def test_a_run_with_no_sun_cannot_start_at_the_first_sun():
	with pytest.raises(ValueError, match="no sunny hour"):
		FirstSunStart().first_hour(np.zeros((4, 2)))


def test_a_higher_threshold_skips_faint_light():
	assert FirstSunStart(sunny_above=0.2).first_hour(SUN) == 3


def test_a_factor_exactly_at_the_threshold_is_not_sunny():
	assert FirstSunStart(sunny_above=0.1).first_hour(SUN) == 3
