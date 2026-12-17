"""Checks the hourly time axis (assumptions A1 and A4)."""

import datetime

import pytest

from backend.app.engine.time_axis import TimeAxis

START_DATE = datetime.date(2025, 1, 1)


def test_one_day_has_twenty_four_hours_numbered_from_zero():
	time_axis = TimeAxis.for_days(START_DATE, day_count=1)

	assert time_axis.hour_count == 24
	assert time_axis.hour_of_day.tolist() == list(range(24))


def test_second_day_has_day_index_one():
	time_axis = TimeAxis.for_days(START_DATE, day_count=2)

	assert time_axis.day_index[:24].tolist() == [0] * 24
	assert time_axis.day_index[24:].tolist() == [1] * 24


def test_a_non_leap_year_has_8760_hours():
	time_axis = TimeAxis.for_days(START_DATE, day_count=365)

	assert time_axis.hour_count == 8760
	assert time_axis.day_count == 365


def test_date_of_hour_moves_to_the_next_day_after_midnight():
	time_axis = TimeAxis.for_days(START_DATE, day_count=3)

	assert time_axis.date_of(23) == START_DATE
	assert time_axis.date_of(24) == datetime.date(2025, 1, 2)


def test_timestamps_use_south_african_time():
	time_axis = TimeAxis.for_days(START_DATE, day_count=1)

	assert str(time_axis.timestamps.tz) == "Africa/Johannesburg"
	assert time_axis.timestamps[0].utcoffset() == datetime.timedelta(hours=2)


def test_there_is_no_daylight_saving_jump_in_a_year():
	# South Africa has no daylight saving, so every step is exactly one hour
	time_axis = TimeAxis.for_days(START_DATE, day_count=365)
	steps = time_axis.timestamps[1:] - time_axis.timestamps[:-1]

	assert set(steps) == {datetime.timedelta(hours=1)}


def test_partial_last_day_is_counted_as_a_day():
	time_axis = TimeAxis(START_DATE, hour_count=30)

	assert time_axis.day_count == 2


def test_zero_hours_is_rejected_with_a_plain_message():
	with pytest.raises(ValueError, match="at least one hour"):
		TimeAxis(START_DATE, hour_count=0)


def test_hours_in_days_gives_the_hour_positions_of_the_requested_days():
	axis = TimeAxis.for_days(datetime.date(2025, 3, 1), 4)

	assert axis.hours_in_days(1, 3).tolist() == list(range(24, 72))


def test_hours_in_days_refuses_days_outside_the_run_or_in_the_wrong_order():
	axis = TimeAxis.for_days(datetime.date(2025, 3, 1), 4)

	for first_day, stop_day in [(-1, 2), (2, 2), (3, 2), (0, 5)]:
		with pytest.raises(ValueError, match="days inside the run"):
			axis.hours_in_days(first_day, stop_day)


def test_cutting_the_first_hours_moves_the_start_and_keeps_the_end():
	full = TimeAxis.for_days(START_DATE, day_count=2)
	cut = full.without_first_hours(6)

	assert cut.hour_count == 42
	assert cut.hour_of_day[0] == 6
	assert cut.timestamps[-1] == full.timestamps[-1]
	assert cut.day_count == 2
	assert cut.day_index[:18].tolist() == [0] * 18
	assert cut.day_index[18] == 1


def test_cutting_twice_adds_up_and_cutting_nothing_changes_nothing():
	full = TimeAxis.for_days(START_DATE, day_count=2)

	assert full.without_first_hours(2).without_first_hours(4).hour_of_day[0] == 6
	assert full.without_first_hours(0).timestamps.equals(full.timestamps)


def test_a_cut_must_leave_an_hour_and_cannot_be_negative():
	full = TimeAxis.for_days(START_DATE, day_count=1)

	with pytest.raises(ValueError, match="at least one hour"):
		full.without_first_hours(24)
	with pytest.raises(ValueError, match="cannot be negative"):
		full.without_first_hours(-1)
	with pytest.raises(ValueError, match="before its first day"):
		TimeAxis(START_DATE, 24, first_hour_offset=-1)


def test_hours_in_days_still_work_on_a_cut_axis():
	cut = TimeAxis.for_days(START_DATE, day_count=2).without_first_hours(6)

	assert cut.hours_in_days(0, 1).tolist() == list(range(18))
	assert cut.hours_in_days(1, 2).tolist() == list(range(18, 42))
