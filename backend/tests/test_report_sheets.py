"""Checks the rows of the Inputs and Summary sheets."""

import datetime

from backend.app.engine.study_summary import StudySummary
from backend.app.reporting.flat_rows import FlatRows
from backend.app.reporting.report_sheets import ReportSheets
from backend.tests.service_examples import study_request


def test_nested_data_gets_readable_paths_in_order():
	data = {"a": {"b": 1, "c": [2, {"d": "x"}]}, "e": None, "f": True}

	assert FlatRows().rows(data) == [
		("a.b", 1),
		("a.c[0]", 2),
		("a.c[1].d", "x"),
		("e", ""),
		("f", True),
	]


def test_other_objects_become_text():
	assert FlatRows().rows({"day": datetime.date(2025, 1, 2)}) == [("day", "2025-01-02")]


def test_inputs_start_with_version_date_and_house_count_then_the_settings():
	rows = ReportSheets().inputs_rows(study_request(), "9.9", "2026-12-17")
	names = [name for name, _ in rows]

	assert rows[:3] == [("software_version", "9.9"), ("created", "2026-12-17"), ("house_count", 4)]
	assert "settings.seed" in names
	assert any(name.startswith("costs.") for name in names)
	assert any(name.startswith("layouts[0]") for name in names)


def test_inputs_never_hold_where_the_houses_are():
	rows = ReportSheets().inputs_rows(study_request(), "9.9", "2026-12-17")
	text = " ".join(f"{name} {value}" for name, value in rows)

	assert "latitude" not in text
	assert "longitude" not in text
	assert "houses" not in text


def test_summary_rows_put_headline_and_warnings_first():
	summary = StudySummary({"cost": {"standalone": 10.0}}, "Linking does not pay.", ["Check sun."])
	rows = ReportSheets().summary_rows(summary)

	assert rows == [
		("headline", "Linking does not pay."),
		("warning", "Check sun."),
		("cost.standalone", 10.0),
	]


def test_tuples_are_opened_up_like_lists():
	assert FlatRows().rows({"a": (5, 6)}) == [("a[0]", 5), ("a[1]", 6)]
