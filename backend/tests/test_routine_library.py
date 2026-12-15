"""Checks the library of daily routines and how the routine slider blends them (assumption B3)."""

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.routine_library import RoutineLibrary


def two_routine_library(**changes):
	# 'plain' uses 24 Wh a day, 1 Wh every hour; 'busy' uses 48 Wh, 2 Wh every hour
	settings = {
		"hourly_watt_hours_by_routine": {"plain": [1.0] * 24, "busy": [2.0] * 24},
		"mix_by_routine": {"plain": 3.0, "busy": 1.0},
		"typical_routine_name": "plain",
	}
	settings.update(changes)

	return RoutineLibrary(**settings)


def test_the_default_library_comes_from_the_defaults_file():
	library = RoutineLibrary.from_defaults()

	assert library.names == tuple(defaults.ROUTINE_HOURLY_WATT_HOURS)
	assert library.typical_routine_name == defaults.TYPICAL_ROUTINE_NAME


def test_the_shape_matrix_has_one_row_per_routine_and_one_column_per_hour():
	shapes = two_routine_library().hourly_watt_hours_matrix()

	assert shapes.shape == (2, 24)
	assert shapes[1].tolist() == [2.0] * 24


def test_with_the_slider_at_zero_everyone_uses_the_typical_routine():
	assert two_routine_library().routine_weights(0.0).tolist() == [1.0, 0.0]


def test_with_the_slider_at_one_routines_follow_the_mix():
	# mix 3 : 1 becomes 75% and 25%
	assert two_routine_library().routine_weights(1.0).tolist() == pytest.approx([0.75, 0.25])


def test_a_slider_in_between_blends_the_two():
	# halfway: 0.5 x typical + 0.5 x mix = 0.5 + 0.375 and 0.125
	assert two_routine_library().routine_weights(0.5).tolist() == pytest.approx([0.875, 0.125])


def test_weights_always_add_up_to_one():
	library = RoutineLibrary.from_defaults()

	for diversity in np.linspace(0.0, 1.0, 11):
		assert library.routine_weights(diversity).sum() == pytest.approx(1.0)


def test_the_default_routines_differ_in_how_much_energy_they_use():
	# a late TV night uses more than a typical day, an early night uses less
	library = RoutineLibrary.from_defaults()
	totals = dict(zip(library.names, library.hourly_watt_hours_matrix().sum(axis=1)))

	assert totals["early_bed"] < totals["typical"] < totals["late_evening"]


def test_a_slider_outside_zero_to_one_is_rejected():
	with pytest.raises(ValueError, match="between 0 and 1"):
		two_routine_library().routine_weights(1.5)


def test_a_routine_must_have_24_hourly_values():
	with pytest.raises(ValueError, match="24 hourly values"):
		two_routine_library(hourly_watt_hours_by_routine={"plain": [1.0] * 23, "busy": [2.0] * 24})


def test_a_routine_cannot_have_negative_energy():
	with pytest.raises(ValueError, match="cannot be negative"):
		two_routine_library(hourly_watt_hours_by_routine={"plain": [-1.0] * 24, "busy": [2.0] * 24})


def test_the_mix_must_name_the_same_routines():
	with pytest.raises(ValueError, match="same routine names"):
		two_routine_library(mix_by_routine={"plain": 1.0})


def test_the_mix_must_have_something_above_zero():
	with pytest.raises(ValueError, match="above zero"):
		two_routine_library(mix_by_routine={"plain": 0.0, "busy": 0.0})


def test_the_typical_routine_must_exist():
	with pytest.raises(ValueError, match="typical routine"):
		two_routine_library(typical_routine_name="missing")
