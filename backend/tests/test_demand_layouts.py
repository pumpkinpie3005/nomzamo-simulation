"""Checks that wide and long demand tables are read into one wide table, with plain errors."""

import pandas as pd
import pytest

from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.long_demand_layout import LongDemandLayout
from backend.app.engine.wide_demand_layout import WideDemandLayout

WIDE = pd.DataFrame(
	{
		"Timestamp": ["2025-03-01 00:00", "2025-03-01 01:00"],
		"House 1": ["1.5", "2"],
		"House 2": ["3", "4.5"],
	}
)
LONG = pd.DataFrame(
	{
		"House_ID": ["a", "b", "a", "b"],
		"Timestamp": ["2025-03-01 00:00"] * 2 + ["2025-03-01 01:00"] * 2,
		"Watt_Hours": ["1.5", "3", "2", "4.5"],
	}
)


def test_each_layout_recognises_only_its_own_headers_whatever_the_capitals_or_spaces():
	assert WideDemandLayout().matches(WIDE.columns)
	assert not WideDemandLayout().matches(LONG.columns[:1])
	assert LongDemandLayout().matches(LONG.columns)
	assert LongDemandLayout().matches(["house id", "TIME", "Energy"])
	assert not LongDemandLayout().matches(WIDE.columns)


def test_a_wide_table_keeps_one_column_per_house_in_file_order():
	table = WideDemandLayout().to_wide(WIDE)

	assert list(table.columns) == ["House 1", "House 2"]
	assert table.to_numpy().tolist() == [[1.5, 3.0], [2.0, 4.5]]
	assert str(table.index[1]) == "2025-03-01 01:00:00"


def test_a_long_table_turns_into_the_same_wide_table_with_houses_in_first_seen_order():
	table = LongDemandLayout().to_wide(LONG)

	assert list(table.columns) == ["a", "b"]
	assert table.to_numpy().tolist() == [[1.5, 3.0], [2.0, 4.5]]


def test_long_rows_in_any_order_give_the_same_numbers_for_each_house():
	shuffled = LONG.iloc[[3, 0, 2, 1]].reset_index(drop=True)
	reordered = LongDemandLayout().to_wide(shuffled)

	assert list(reordered.columns) == ["b", "a"]  # houses keep the order they are first seen in
	assert reordered[["a", "b"]].equals(LongDemandLayout().to_wide(LONG))


def test_a_bad_date_is_reported_with_its_spreadsheet_row():
	bad = WIDE.copy()
	bad.loc[1, "Timestamp"] = "not a date"

	with pytest.raises(DemandFileError) as caught:
		WideDemandLayout().to_wide(bad)

	assert "Row 3" in caught.value.problems[0] and "date and time" in caught.value.problems[0]


def test_a_text_or_blank_number_is_reported_with_its_row_and_house():
	bad = WIDE.copy()
	bad.loc[0, "House 2"] = "lots"
	bad.loc[1, "House 1"] = ""

	with pytest.raises(DemandFileError) as caught:
		WideDemandLayout().to_wide(bad)

	text = " ".join(caught.value.problems)
	assert "Row 2" in text and "House 2" in text and "Row 3" in text and "House 1" in text


def test_the_same_house_and_time_twice_in_a_long_table_is_reported():
	duplicated = pd.concat([LONG, LONG.iloc[[0]]], ignore_index=True)

	with pytest.raises(DemandFileError, match="twice"):
		LongDemandLayout().to_wide(duplicated)


def test_the_same_time_twice_in_a_wide_table_is_reported():
	duplicated = pd.concat([WIDE, WIDE.iloc[[0]]], ignore_index=True)

	with pytest.raises(DemandFileError, match="twice"):
		WideDemandLayout().to_wide(duplicated)


def test_a_wide_table_with_no_house_columns_is_refused():
	with pytest.raises(DemandFileError, match="at least one house"):
		WideDemandLayout().to_wide(WIDE[["Timestamp"]])


def test_a_missing_house_in_a_long_table_leaves_a_gap_that_is_reported():
	gappy = LONG.iloc[[0, 1, 2]].reset_index(drop=True)  # house b has no value at 01:00

	with pytest.raises(DemandFileError, match="no value"):
		LongDemandLayout().to_wide(gappy)
