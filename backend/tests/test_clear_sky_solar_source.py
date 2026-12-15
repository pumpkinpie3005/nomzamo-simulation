"""Checks the calculated clear-sky solar source against what the sun does at Ermelo."""

import datetime

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.clear_sky_solar_source import ClearSkySolarSource
from backend.app.engine.time_axis import TimeAxis

JUNE_DAY = TimeAxis.for_days(datetime.date(2025, 6, 21), 1)
DECEMBER_DAY = TimeAxis.for_days(datetime.date(2025, 12, 21), 1)
SOURCE = ClearSkySolarSource.from_defaults()


def lit_hours(source, axis):
	return np.flatnonzero(source.hourly_factors(axis) > 0)


def test_there_is_one_value_per_hour_and_none_is_negative():
	factors = SOURCE.hourly_factors(TimeAxis.for_days(datetime.date(2025, 1, 1), 10))

	assert factors.shape == (240,)
	assert (factors >= 0).all()


def test_the_night_has_no_sun_and_the_middle_of_the_day_has_the_most():
	factors = SOURCE.hourly_factors(DECEMBER_DAY)

	assert factors[[0, 1, 2, 3, 22, 23]].sum() == 0.0
	assert int(factors.argmax()) in (11, 12)


def test_midsummer_day_at_ermelo_runs_from_about_five_to_about_seven_in_the_evening():
	hours = lit_hours(SOURCE, DECEMBER_DAY)

	assert (hours[0], hours[-1]) == (5, 18)


def test_midwinter_day_at_ermelo_is_shorter_with_sun_from_about_seven_to_about_five():
	hours = lit_hours(SOURCE, JUNE_DAY)

	# sunrise is about 06:40 and sunset about 17:15, and an hour counts by the sun at its middle
	assert (hours[0], hours[-1]) == (7, 16)


def test_the_southern_summer_gives_more_energy_than_the_southern_winter():
	assert SOURCE.hourly_factors(DECEMBER_DAY).sum() > 1.5 * SOURCE.hourly_factors(JUNE_DAY).sum()


def test_a_midsummer_day_gives_a_believable_amount_of_energy_per_watt_of_panel():
	# a clear midsummer day at 26.5 S gives about 8 to 9 kWh per m2 on a flat surface;
	# the default output fraction (0.7) then takes it down to about 5.6 to 6.3
	energy = SOURCE.hourly_factors(DECEMBER_DAY).sum()

	assert 0.7 * 7.5 < energy < 0.7 * 9.2


def test_the_output_fraction_scales_every_hour_exactly():
	full = ClearSkySolarSource(-26.5, 30.0, 1.0).hourly_factors(DECEMBER_DAY)
	half = ClearSkySolarSource(-26.5, 30.0, 0.5).hourly_factors(DECEMBER_DAY)

	assert np.allclose(half, full / 2)


def test_a_place_further_east_gets_its_sun_earlier():
	east = ClearSkySolarSource(-26.5, 35.0, 1.0).hourly_factors(DECEMBER_DAY)
	west = ClearSkySolarSource(-26.5, 25.0, 1.0).hourly_factors(DECEMBER_DAY)

	assert east.argmax() <= west.argmax()
	assert east[5] > west[5]


def test_the_default_source_uses_the_location_and_fraction_from_the_defaults_file():
	source = ClearSkySolarSource.from_defaults()
	same = ClearSkySolarSource(
		defaults.VILLAGE_LATITUDE_DEGREES,
		defaults.VILLAGE_LONGITUDE_DEGREES,
		defaults.CLEAR_SKY_OUTPUT_FRACTION,
	)

	assert (source.hourly_factors(DECEMBER_DAY) == same.hourly_factors(DECEMBER_DAY)).all()


def test_the_source_says_it_is_calculated_not_measured():
	assert "clear-sky" in SOURCE.label.lower()


@pytest.mark.parametrize(
	"latitude, longitude, fraction",
	[
		(-91.0, 30.0, 1.0),
		(91.0, 30.0, 1.0),
		(-26.0, 181.0, 1.0),
		(-26.0, 30.0, 0.0),
		(-26.0, 30.0, 1.5),
	],
)
def test_places_off_the_globe_or_a_fraction_outside_zero_to_one_are_refused(
	latitude, longitude, fraction
):
	with pytest.raises(ValueError):
		ClearSkySolarSource(latitude, longitude, fraction)


def test_a_year_for_a_big_village_is_one_cheap_calculation():
	axis = TimeAxis.for_days(datetime.date(2025, 1, 1), 365)
	solar = SOURCE.solar_for(100_000, axis)

	assert solar.shape == (8760, 100_000)
