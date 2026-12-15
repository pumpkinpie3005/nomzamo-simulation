"""Checks reading real files: csv and Excel, both layouts, and plain errors for bad files."""

import pandas as pd
import pytest

from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.demand_file_reader import DemandFileReader

WIDE_TEXT = "Timestamp,House 1,House 2\n2025-03-01 00:00,1,2\n2025-03-01 01:00,3,4\n"
LONG_TEXT = (
	"house_id,timestamp,watt_hours\n"
	"a,2025-03-01 00:00,1\nb,2025-03-01 00:00,2\na,2025-03-01 01:00,3\nb,2025-03-01 01:00,4\n"
)


def write(tmp_path, name, text):
	path = tmp_path / name
	path.write_text(text, encoding="utf-8")

	return path


def test_a_wide_csv_is_read_into_hourly_watt_hours(tmp_path):
	table = DemandFileReader().read(write(tmp_path, "wide.csv", WIDE_TEXT))

	assert table.house_labels == ("House 1", "House 2")
	assert table.values.tolist() == [[1.0, 2.0], [3.0, 4.0]]


def test_a_long_csv_gives_the_same_numbers(tmp_path):
	table = DemandFileReader().read(write(tmp_path, "long.csv", LONG_TEXT))

	assert table.house_labels == ("a", "b")
	assert table.values.tolist() == [[1.0, 2.0], [3.0, 4.0]]


def test_an_excel_file_is_read_like_a_csv_even_with_real_dates_and_numbers(tmp_path):
	frame = pd.DataFrame(
		{
			"Timestamp": pd.to_datetime(["2025-03-01 00:00", "2025-03-01 01:00"]),
			"House 1": [1, 3],
			"House 2": [2.0, 4.0],
		}
	)
	path = tmp_path / "wide.xlsx"
	frame.to_excel(path, index=False)

	assert DemandFileReader().read(path).values.tolist() == [[1.0, 2.0], [3.0, 4.0]]


def test_an_excel_file_with_a_demand_sheet_after_a_readme_sheet_reads_the_demand_sheet(tmp_path):
	path = tmp_path / "two_sheets.xlsx"
	with pd.ExcelWriter(path) as writer:
		pd.DataFrame({"Read me": ["instructions"]}).to_excel(
			writer, sheet_name="Read me", index=False
		)
		pd.read_csv(write(tmp_path, "w.csv", WIDE_TEXT)).to_excel(
			writer, sheet_name="Demand", index=False
		)

	assert DemandFileReader().read(path).house_count == 2


def test_the_unit_chosen_by_the_engineer_is_applied(tmp_path):
	kilowatt_hours = (
		"Timestamp,House 1,House 2\n2025-03-01 00:00,0.1,0.2\n2025-03-01 01:00,0.3,0.4\n"
	)
	table = DemandFileReader().read(write(tmp_path, "k.csv", kilowatt_hours), unit="kWh")

	assert table.values[0].tolist() == [100.0, 200.0]


@pytest.mark.parametrize(
	"name, text, message",
	[
		("empty.csv", "", "empty"),
		("headers_only.csv", "Timestamp,House 1\n", "no rows"),
		("odd.csv", "a,b,c\n1,2,3\n", "could not tell"),
		("notes.txt", "hello", "csv or xlsx"),
	],
)
def test_bad_files_give_a_plain_message(tmp_path, name, text, message):
	with pytest.raises(DemandFileError, match=f"(?i){message}"):
		DemandFileReader().read(write(tmp_path, name, text))


def test_a_missing_file_gives_a_plain_message(tmp_path):
	with pytest.raises(DemandFileError, match="could not be found"):
		DemandFileReader().read(tmp_path / "nothing.csv")


def test_problems_inside_the_file_come_through_with_their_rows(tmp_path):
	text = "Timestamp,House 1\n2025-03-01 00:00,1\n2025-03-01 01:00,oops\n"

	with pytest.raises(DemandFileError, match="Row 3"):
		DemandFileReader().read(write(tmp_path, "bad.csv", text))
