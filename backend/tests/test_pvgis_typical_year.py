"""Checks that PVGIS hourly data becomes a typical year of solar factors."""

import datetime
import json

import numpy as np
import pytest

from backend.app.engine.pvgis_typical_year import PvgisTypicalYear
from backend.app.engine.time_axis import TimeAxis
from backend.tests.pvgis_samples import pvgis_json

NEW_YEAR_DAY = TimeAxis.for_days(datetime.date(2025, 1, 1), 1)
NEW_YEAR_DAYS = [(12, 31), (1, 1)]  # local midnight in South Africa is 22:00 UTC the day before


def test_the_factor_is_watts_per_watt_of_panel_at_the_matching_utc_hour():
	typical = PvgisTypicalYear.from_json_text(pvgis_json({2019: 1.0}, NEW_YEAR_DAYS))
	factors = typical.factors_for(NEW_YEAR_DAY)

	# local hour 12 is UTC hour 10, where the sample gives 800 W from a 1 kW panel
	assert factors[12] == pytest.approx(0.8)
	assert factors[0] == pytest.approx(0.0)


def test_each_local_hour_reads_the_utc_hour_two_hours_earlier():
	typical = PvgisTypicalYear.from_json_text(pvgis_json({2019: 1.0}, NEW_YEAR_DAYS))
	factors = typical.factors_for(NEW_YEAR_DAY)

	assert factors[11] == pytest.approx(0.7)  # UTC 09
	assert factors[13] == pytest.approx(0.7)  # UTC 11


def test_years_are_averaged_into_one_typical_year():
	text = pvgis_json({2019: 1.0, 2020: 0.5}, NEW_YEAR_DAYS)

	assert PvgisTypicalYear.from_json_text(text).factors_for(NEW_YEAR_DAY)[12] == pytest.approx(0.6)


def test_a_bigger_panel_in_the_download_gives_smaller_factors_per_watt():
	text = pvgis_json({2019: 1.0}, NEW_YEAR_DAYS)
	typical = PvgisTypicalYear.from_json_text(text, peak_power_kilowatts=2.0)

	assert typical.factors_for(NEW_YEAR_DAY)[12] == pytest.approx(0.4)


def test_the_same_data_serves_any_year_of_the_run():
	typical = PvgisTypicalYear.from_json_text(pvgis_json({2019: 1.0}, NEW_YEAR_DAYS))
	later = TimeAxis.for_days(datetime.date(2031, 1, 1), 1)

	assert (typical.factors_for(later) == typical.factors_for(NEW_YEAR_DAY)).all()


def test_a_leap_day_borrows_feb_28_when_no_downloaded_year_had_one():
	days = [(2, 27), (2, 28), (3, 1)]
	days_differ = lambda month, day: day / 100.0  # makes Feb 27 and Feb 28 give different sun
	typical = PvgisTypicalYear.from_json_text(pvgis_json({2019: 1.0, 2021: 2.0}, days, days_differ))
	leap_day = TimeAxis.for_days(datetime.date(2028, 2, 29), 1)
	feb_28 = TimeAxis.for_days(datetime.date(2027, 2, 28), 1)

	assert (typical.factors_for(leap_day) == typical.factors_for(feb_28)).all()
	assert typical.factors_for(leap_day)[12] == pytest.approx(0.8 * 0.28 * 1.5)


def test_a_leap_day_in_the_data_is_used_as_it_is():
	days = [(2, 27), (2, 28), (2, 29), (3, 1)]
	typical = PvgisTypicalYear.from_json_text(pvgis_json({2020: 1.0}, days))
	leap_day = TimeAxis.for_days(datetime.date(2028, 2, 29), 1)

	assert typical.factors_for(leap_day)[12] == pytest.approx(0.8)


def test_a_run_outside_the_downloaded_days_is_refused_with_a_plain_message():
	typical = PvgisTypicalYear.from_json_text(pvgis_json({2019: 1.0}, NEW_YEAR_DAYS))
	july = TimeAxis.for_days(datetime.date(2025, 7, 1), 1)

	with pytest.raises(ValueError, match="does not cover every hour"):
		typical.factors_for(july)


@pytest.mark.parametrize("text", ["not json", "{}", '{"outputs": {}}', "[1, 2]"])
def test_a_file_that_is_not_pvgis_hourly_json_is_refused_with_a_plain_message(text):
	with pytest.raises(ValueError, match="not PVGIS hourly JSON"):
		PvgisTypicalYear.from_json_text(text)


def test_data_with_no_hourly_rows_is_refused():
	with pytest.raises(ValueError, match="no hourly values"):
		PvgisTypicalYear.from_json_text(json.dumps({"outputs": {"hourly": []}}))


def test_factors_are_never_negative_and_have_one_value_per_hour():
	typical = PvgisTypicalYear.from_json_text(pvgis_json({2019: 1.0}, NEW_YEAR_DAYS))
	factors = typical.factors_for(TimeAxis.for_days(datetime.date(2025, 1, 1), 1))

	assert factors.shape == (24,)
	assert np.all(factors >= 0)
