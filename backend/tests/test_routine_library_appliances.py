"""Checks the TV extra and fridge load that a routine library can carry (assumption B14)."""

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.routine_library import RoutineLibrary


def library_with(**changes):
	# 'plain' and 'busy' routines; TV adds 10 Wh in hour 20 of 'busy' only; a fridge uses 5 Wh every hour
	settings = {
		"hourly_watt_hours_by_routine": {"plain": [1.0] * 24, "busy": [2.0] * 24},
		"mix_by_routine": {"plain": 3.0, "busy": 1.0},
		"typical_routine_name": "plain",
		"tv_extra_watt_hours_by_routine": {
			"plain": [0.0] * 24,
			"busy": [0.0] * 20 + [10.0] + [0.0] * 3,
		},
		"fridge_hourly_watt_hours": [5.0] * 24,
	}
	settings.update(changes)

	return RoutineLibrary(**settings)


def test_the_tv_extra_matrix_has_one_row_per_routine_in_the_same_order_as_the_shapes():
	matrix = library_with().tv_extra_watt_hours_matrix()

	assert matrix.shape == (2, 24)
	assert matrix[1, 20] == 10.0
	assert matrix[0].sum() == 0.0


def test_the_fridge_load_has_one_value_per_hour_of_the_day():
	fridge = library_with().fridge_hourly_watt_hours()

	assert fridge.shape == (24,)
	assert (fridge == 5.0).all()


def test_without_appliance_numbers_a_library_adds_nothing_so_older_uses_still_work():
	plain = library_with(tv_extra_watt_hours_by_routine=None, fridge_hourly_watt_hours=None)

	assert plain.tv_extra_watt_hours_matrix().sum() == 0.0
	assert plain.fridge_hourly_watt_hours().sum() == 0.0


def test_the_matrices_are_copies_so_callers_cannot_change_the_library():
	library = library_with()
	library.tv_extra_watt_hours_matrix()[:] = 99.0
	library.fridge_hourly_watt_hours()[:] = 99.0

	assert library.tv_extra_watt_hours_matrix().max() == 10.0
	assert library.fridge_hourly_watt_hours().max() == 5.0


@pytest.mark.parametrize(
	"changes, message",
	[
		({"tv_extra_watt_hours_by_routine": {"plain": [0.0] * 24}}, "same routine names"),
		(
			{"tv_extra_watt_hours_by_routine": {"plain": [0.0] * 24, "busy": [0.0] * 23}},
			"24 hourly",
		),
		(
			{"tv_extra_watt_hours_by_routine": {"plain": [0.0] * 24, "busy": [-1.0] + [0.0] * 23}},
			"negative",
		),
		({"fridge_hourly_watt_hours": [5.0] * 23}, "fridge"),
		({"fridge_hourly_watt_hours": [-5.0] + [5.0] * 23}, "fridge"),
	],
)
def test_bad_appliance_numbers_are_refused_with_a_plain_message(changes, message):
	with pytest.raises(ValueError, match=message):
		library_with(**changes)


def test_the_default_library_carries_the_default_tv_and_fridge_numbers():
	library = RoutineLibrary.from_defaults()

	assert library.fridge_hourly_watt_hours().tolist() == list(defaults.FRIDGE_HOURLY_WATT_HOURS)
	assert library.tv_extra_watt_hours_matrix().shape == (len(library.names), 24)
	assert np.all(library.tv_extra_watt_hours_matrix() >= 0)
