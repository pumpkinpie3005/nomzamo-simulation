"""Checks what every solar source must do, using a tiny made-up source."""

import datetime

import numpy as np
import pytest

from backend.app.engine.solar_profile_source import SolarProfileSource
from backend.app.engine.time_axis import TimeAxis

AXIS = TimeAxis.for_days(datetime.date(2025, 3, 1), 3)


class RisingSource(SolarProfileSource):
	# hour i has factor i / 100, so every hour is easy to recognise

	label = "made-up test source"

	def __init__(self, series=None):
		self._series = series

	def hourly_factors(self, time_axis):
		if self._series is not None:
			return self._series

		return np.arange(time_axis.hour_count) / 100.0


def test_the_whole_run_has_one_row_per_hour_and_one_column_per_house():
	solar = RisingSource().solar_for(5, AXIS)

	assert solar.shape == (72, 5)
	assert (solar[:, 0] == solar[:, 4]).all()


def test_chunks_of_days_match_the_matching_rows_of_the_whole_run():
	source = RisingSource()
	whole = source.solar_for(4, AXIS)
	chunk = source.solar_for_days(4, AXIS, 1, 3)

	assert (chunk == whole[24:72]).all()


def test_the_rows_are_shared_not_copied_so_a_huge_village_costs_no_memory():
	solar = RisingSource().solar_for_days(100_000, AXIS, 0, 1)

	assert solar.strides[1] == 0
	assert solar.shape == (24, 100_000)


def test_a_wrong_length_series_is_refused():
	with pytest.raises(ValueError, match="one value for each hour"):
		RisingSource(np.zeros(10)).solar_for(2, AXIS)


@pytest.mark.parametrize("bad_value", [-0.1, np.nan, np.inf])
def test_negative_or_non_finite_values_are_refused(bad_value):
	series = np.zeros(72)
	series[5] = bad_value

	with pytest.raises(ValueError, match="finite and not negative"):
		RisingSource(series).solar_for(2, AXIS)


def test_days_outside_the_run_are_refused():
	with pytest.raises(ValueError, match="days inside the run"):
		RisingSource().solar_for_days(2, AXIS, 2, 4)


def test_the_engine_accepts_the_broadcast_view_directly():
	from backend.app.engine.hourly_dispatch_engine import HourlyDispatchEngine
	from backend.app.engine.pv_fleet import PvFleet
	from backend.tests.reference_equipment import reference_battery

	solar = RisingSource().solar_for(2, AXIS)
	demand = np.full((72, 2), 1.0)
	result = HourlyDispatchEngine().run(
		PvFleet([10.0, 20.0]), reference_battery(capacity_watt_hours=[100.0, 100.0]), demand, solar
	)

	assert result.total_watt_hours("pv_generation_watt_hours").shape == (2,)


def daylight_series(first_sunny_hour_of_day):
	# a made-up sun: nothing before the given hour of each day, a flat 0.5 from then on
	hour_of_day = np.arange(AXIS.hour_count) % 24

	return np.where(hour_of_day >= first_sunny_hour_of_day, 0.5, 0.0)


def test_the_first_sunny_hour_is_the_first_hour_with_any_sun():
	assert RisingSource(daylight_series(6)).first_sunny_hour(AXIS) == 6
	assert RisingSource(daylight_series(0)).first_sunny_hour(AXIS) == 0


def test_a_first_day_without_sun_starts_at_hour_zero():
	dark_first_day = np.concatenate([np.zeros(24), np.full(AXIS.hour_count - 24, 0.5)])

	assert RisingSource(dark_first_day).first_sunny_hour(AXIS) == 0


def test_the_first_sunny_hour_is_found_on_the_first_day_only():
	late_sun = np.zeros(AXIS.hour_count)
	late_sun[30] = 0.5

	assert RisingSource(late_sun).first_sunny_hour(AXIS) == 0
