"""Checks the Excel workbook of a real four-house study, read back from the file."""

import pytest
from openpyxl import load_workbook

from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.reporting.excel_report_writer import ExcelReportWriter
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.tests.service_examples import study_request

FIRST_SUNNY_HOUR = 5  # the clear-sky sun at Ermelo on 1 January rises in the fifth hour


@pytest.fixture(scope="module")
def workbook(tmp_path_factory):
	# one real study, written once and read back; every test looks at the same file
	folder = tmp_path_factory.mktemp("report")
	request = study_request()
	inputs = StudyInputFactory(PvgisCache(folder / "cache")).build(request)
	outcome = StudyPipelineFactory().build(request.costs).run(inputs, request.layouts)
	path = folder / "report.xlsx"
	ExcelReportWriter().write(path, request, outcome, "9.9", "2026-12-17", inputs.time_axis)

	return load_workbook(path), outcome


def test_sheets_are_inputs_summary_the_village_then_each_sampled_house(workbook):
	book, outcome = workbook
	houses = [f"House {house + 1} hourly" for house in outcome.sampled_houses]

	assert book.sheetnames == ["Inputs", "Summary", "Village hourly", *houses]


def test_inputs_sheet_has_a_header_and_the_version_and_date(workbook):
	book, _ = workbook
	rows = list(book["Inputs"].values)

	assert rows[0] == ("Name", "Value")
	assert rows[1] == ("software_version", "9.9")
	assert rows[2] == ("created", "2026-12-17")


def test_summary_sheet_starts_with_the_headline(workbook):
	book, outcome = workbook

	assert list(book["Summary"].values)[1] == ("headline", outcome.summary.headline)


def test_village_sheet_has_one_row_per_hour_and_net_is_generation_minus_demand_in_every_row(
	workbook,
):
	book, _ = workbook
	rows = list(book["Village hourly"].values)
	titles = rows[0]
	demand, sun, net = (
		titles.index(name) for name in titles if name.startswith(("Demand", "PV gen", "Net"))
	)

	assert len(rows) - 1 == 48 - FIRST_SUNNY_HOUR
	assert all(row[net] == pytest.approx(row[sun] - row[demand]) for row in rows[1:])


def test_village_demand_is_the_sum_of_the_house_sheets_when_every_house_is_sampled(workbook):
	book, outcome = workbook
	column = next(iter(book["Village hourly"].values)).index("Demand (kWh)")
	village = [row[column] for row in list(book["Village hourly"].values)[1:]]
	houses = [
		[row[column] for row in list(book[f"House {house + 1} hourly"].values)[1:]]
		for house in outcome.sampled_houses
	]

	assert village == pytest.approx([sum(hour) for hour in zip(*houses, strict=True)])


def test_header_cells_are_bold_arial(workbook):
	book, _ = workbook
	cell = book["Village hourly"]["A1"]

	assert cell.font.bold
	assert cell.font.name == "Arial"
	assert book["Village hourly"].freeze_panes == "A2"


def test_no_hourly_sheets_are_written_when_no_layout_could_be_checked(tmp_path):
	class NoCheck:
		check = None
		sampled_houses = (0,)
		summary = type(
			"Summary",
			(),
			{
				"headline": "none",
				"warnings": [],
				"to_dict": lambda self: {"headline": "none", "warnings": []},
			},
		)()

	ExcelReportWriter().write(tmp_path / "x.xlsx", study_request(), NoCheck(), "1", "today")

	assert load_workbook(tmp_path / "x.xlsx").sheetnames == ["Inputs", "Summary"]


def test_the_village_sheet_starts_at_the_first_sunny_hour_and_ends_at_the_end_of_the_run(workbook):
	book, _ = workbook
	rows = list(book["Village hourly"].values)

	assert rows[0][:2] == ("Date and hour", "Hour of day")
	assert rows[1][0] == "2026-01-01 05:00"
	assert rows[1][1] == FIRST_SUNNY_HOUR
	assert rows[-1][0] == "2026-01-02 23:00"
