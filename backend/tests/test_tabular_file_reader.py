"""Checks the shared csv and Excel loader, using its own kind of error."""

import pandas as pd
import pytest

from backend.app.engine.file_problems_error import FileProblemsError
from backend.app.engine.tabular_file_reader import TabularFileReader


class SpecialError(FileProblemsError):
	pass


def test_a_csv_is_read_with_every_cell_as_text(tmp_path):
	path = tmp_path / "a.csv"
	path.write_text("x,y\n1,\n", encoding="utf-8")
	frame = TabularFileReader().load(path)

	assert frame.to_dict("records") == [{"x": "1", "y": ""}]


def test_an_excel_file_reads_the_preferred_sheet_or_else_the_first(tmp_path):
	path = tmp_path / "a.xlsx"
	with pd.ExcelWriter(path) as writer:
		pd.DataFrame({"first": [1]}).to_excel(writer, sheet_name="Notes", index=False)
		pd.DataFrame({"wanted": [2]}).to_excel(writer, sheet_name="Data", index=False)

	assert list(TabularFileReader(preferred_sheet_name="Data").load(path).columns) == ["wanted"]
	assert list(TabularFileReader(preferred_sheet_name="Nope").load(path).columns) == ["first"]


@pytest.mark.parametrize(
	"name, text, message",
	[
		("gone.csv", None, "could not be found"),
		("a.txt", "x", "csv or xlsx"),
		("e.csv", "", "empty"),
	],
)
def test_problems_are_raised_as_the_error_class_given(tmp_path, name, text, message):
	path = tmp_path / name
	if text is not None:
		path.write_text(text, encoding="utf-8")

	with pytest.raises(SpecialError, match=message):
		TabularFileReader(SpecialError).load(path)
