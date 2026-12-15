"""Checks the rules an uploaded demand table must pass, and that finer data becomes hourly Wh."""

import datetime

import numpy as np
import pandas as pd
import pytest

from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.time_axis import TimeAxis
from backend.app.engine.uploaded_demand_table import UploadedDemandTable


def table_of(values, start="2025-03-01 00:00", freq="h"):
	# values is (rows, houses); houses are called h1, h2, ...
	values = np.array(values, dtype=float)
	index = pd.date_range(start, periods=values.shape[0], freq=freq)

	return pd.DataFrame(values, index=index, columns=[f"h{n + 1}" for n in range(values.shape[1])])


def problems_of(frame, **settings):
	with pytest.raises(DemandFileError) as caught:
		UploadedDemandTable.from_wide(frame, **settings)

	return " ".join(caught.value.problems)


def test_a_good_hourly_table_keeps_its_numbers_and_house_names():
	table = UploadedDemandTable.from_wide(table_of([[1, 2], [3, 4]]))

	assert table.house_labels == ("h1", "h2")
	assert table.house_count == 2
	assert table.values.tolist() == [[1.0, 2.0], [3.0, 4.0]]


def test_kilowatt_hours_are_turned_into_watt_hours():
	table = UploadedDemandTable.from_wide(table_of([[0.01, 0.02]]), unit="kWh")

	assert table.values.tolist() == [[10.0, 20.0]]


def test_an_unknown_unit_is_refused_and_the_known_ones_are_listed():
	text = problems_of(table_of([[1]]), unit="MWh")

	assert "MWh" in text and "Wh" in text and "kWh" in text


def test_quarter_hour_energy_is_added_up_into_hours():
	rows = [[1.0], [2.0], [3.0], [4.0], [10.0], [10.0], [10.0], [10.0]]
	table = UploadedDemandTable.from_wide(table_of(rows, freq="15min"))

	assert table.values.tolist() == [[10.0], [40.0]]


def test_a_row_missing_in_the_middle_is_reported_with_the_gap():
	frame = table_of([[1], [1], [1], [1]]).drop(index=pd.Timestamp("2025-03-01 02:00"))

	assert "2025-03-01 02:00" in problems_of(frame) and "missing" in problems_of(frame)


def test_a_step_that_does_not_fit_into_an_hour_is_refused():
	assert "fit evenly into an hour" in problems_of(table_of([[1]] * 4, freq="45min"))


def test_an_incomplete_last_hour_is_reported():
	assert "incomplete hour" in problems_of(table_of([[1]] * 6, freq="15min"))


def test_a_negative_number_is_reported_with_house_and_time():
	text = problems_of(table_of([[1, -0.5], [3, 4]]))

	assert "h2" in text and "negative" in text and "2025-03-01 00:00" in text


def test_a_value_too_big_for_one_house_is_reported_and_suggests_the_unit():
	text = problems_of(table_of([[1, 900.0]]))

	assert "h2" in text and "check the unit" in text


def test_the_size_check_uses_watt_hours_even_when_the_file_is_in_kilowatt_hours():
	assert "check the unit" in problems_of(table_of([[0.9]]), unit="kWh")
	UploadedDemandTable.from_wide(table_of([[0.4]]), unit="kWh")


def test_a_table_with_no_rows_or_no_houses_is_refused():
	assert "no rows" in problems_of(table_of(np.zeros((0, 2))))
	assert "no houses" in problems_of(table_of(np.zeros((3, 1))).iloc[:, :0])


def test_values_for_an_axis_line_up_by_clock_time():
	table = UploadedDemandTable.from_wide(table_of(np.arange(48).reshape(48, 1)))
	axis = TimeAxis.for_days(datetime.date(2025, 3, 2), 1)

	assert table.values_for(axis)[:, 0].tolist() == list(range(24, 48))


def test_an_axis_that_runs_past_the_file_is_refused_naming_the_first_missing_hour():
	table = UploadedDemandTable.from_wide(table_of(np.ones((24, 1))))
	axis = TimeAxis.for_days(datetime.date(2025, 3, 1), 2)

	with pytest.raises(DemandFileError, match="2025-03-02 00:00"):
		table.values_for(axis)


def test_the_returned_values_are_a_copy_so_callers_cannot_change_the_table():
	table = UploadedDemandTable.from_wide(table_of([[1.0]]))
	table.values[:] = 99.0

	assert table.values.tolist() == [[1.0]]
