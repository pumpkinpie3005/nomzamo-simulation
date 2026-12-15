"""Checks the blank demand template: right hours, right houses, readable once filled in."""

import datetime

import pandas as pd
import pytest

from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.demand_file_reader import DemandFileReader
from backend.app.engine.demand_template_writer import DemandTemplateWriter
from backend.app.engine.time_axis import TimeAxis

AXIS = TimeAxis.for_days(datetime.date(2025, 3, 1), 2)
HOUSES = ["House 1", "House 2", "House 3"]


def test_the_csv_template_has_a_row_for_every_hour_and_a_column_for_every_house(tmp_path):
	path = DemandTemplateWriter().write(tmp_path / "template.csv", HOUSES, AXIS)
	frame = pd.read_csv(path, dtype=str, keep_default_na=False)

	assert list(frame.columns) == ["Timestamp", *HOUSES]
	assert len(frame) == 48
	assert frame["Timestamp"].iloc[0] == "2025-03-01 00:00"
	assert frame["Timestamp"].iloc[-1] == "2025-03-02 23:00"
	assert (frame[HOUSES] == "").all().all()


def test_a_template_that_is_not_filled_in_is_refused_by_the_reader_with_a_plain_message(tmp_path):
	path = DemandTemplateWriter().write(tmp_path / "template.csv", HOUSES, AXIS)

	with pytest.raises(DemandFileError, match="no number for House 1"):
		DemandFileReader().read(path)


@pytest.mark.parametrize("name", ["template.csv", "template.xlsx"])
def test_a_filled_in_template_is_read_back_exactly(tmp_path, name):
	path = DemandTemplateWriter().write(tmp_path / name, HOUSES, AXIS)
	frame = (
		pd.read_csv(path, dtype=str, keep_default_na=False)
		if name.endswith("csv")
		else pd.read_excel(path, sheet_name="Demand")
	)
	frame[HOUSES] = [[hour + house for house in range(3)] for hour in range(48)]
	if name.endswith("csv"):
		frame.to_csv(path, index=False)
	else:
		frame.to_excel(path, sheet_name="Demand", index=False)

	table = DemandFileReader().read(path)

	assert table.values.shape == (48, 3)
	assert table.values[5].tolist() == [5.0, 6.0, 7.0]


def test_the_excel_template_has_a_demand_sheet_and_a_plain_read_me_sheet(tmp_path):
	path = DemandTemplateWriter().write(tmp_path / "template.xlsx", HOUSES, AXIS)
	sheets = pd.read_excel(path, sheet_name=None, dtype=object)

	assert list(sheets) == ["Demand", "Read me"]
	text = " ".join(sheets["Read me"].iloc[:, 0].dropna().astype(str))
	assert "Wh" in text and "hour" in text and "local" in text


def test_an_unknown_file_type_is_refused(tmp_path):
	with pytest.raises(DemandFileError, match="csv or xlsx"):
		DemandTemplateWriter().write(tmp_path / "template.txt", HOUSES, AXIS)


def test_a_template_needs_at_least_one_house(tmp_path):
	with pytest.raises(DemandFileError, match="at least one house"):
		DemandTemplateWriter().write(tmp_path / "template.csv", [], AXIS)
