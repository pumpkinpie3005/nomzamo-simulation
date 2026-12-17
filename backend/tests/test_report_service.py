"""Checks that a saved run can be repeated into an Excel file that matches the run."""

import pytest
from openpyxl import load_workbook

from backend.app.db.run_not_found_error import RunNotFoundError
from backend.app.db.sqlite_result_repository import SqliteResultRepository
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.reporting.excel_report_writer import ExcelReportWriter
from backend.app.services.job import Job
from backend.app.services.report_service import ReportService
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService
from backend.tests.service_examples import study_request


def services(tmp_path):
	repository = SqliteResultRepository(tmp_path / "history.db")
	inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))
	study = StudyService(repository, inputs, StudyPipelineFactory())
	report = ReportService(
		repository, inputs, StudyPipelineFactory(), ExcelReportWriter(), tmp_path / "reports"
	)

	return study, report, repository


def test_the_report_repeats_the_saved_run_and_its_headline_matches(tmp_path):
	study, report, repository = services(tmp_path)
	run_id = study.run(study_request(), Job("a"))

	assert report.build(run_id, Job("b")) == run_id
	book = load_workbook(report.report_path(run_id))
	headline = list(book["Summary"].values)[1]

	assert headline == ("headline", repository.load(run_id).summary["headline"])
	assert list(book["Inputs"].values)[1] == (
		"software_version",
		repository.load(run_id).software_version,
	)
	assert "Village hourly" in book.sheetnames


def test_the_report_uses_the_name_the_run_has_now(tmp_path):
	study, report, repository = services(tmp_path)
	run_id = study.run(study_request(), Job("a"))
	repository.rename(run_id, "Better name")
	report.build(run_id, Job("b"))
	rows = dict(load_workbook(report.report_path(run_id))["Inputs"].values)

	assert rows["run_name"] == "Better name"


def test_the_report_file_is_named_after_the_run_inside_the_report_folder(tmp_path):
	study, report, _ = services(tmp_path)
	run_id = study.run(study_request(), Job("a"))

	assert report.report_path(run_id) == tmp_path / "reports" / f"{run_id}.xlsx"


def test_an_unknown_run_is_an_error_not_a_path(tmp_path):
	_, report, _ = services(tmp_path)

	with pytest.raises(RunNotFoundError):
		report.report_path("../../etc/passwd")
	with pytest.raises(RunNotFoundError):
		report.build("nope", Job("b"))


def test_the_last_progress_line_says_the_file_is_being_written(tmp_path):
	study, report, _ = services(tmp_path)
	run_id = study.run(study_request(), Job("a"))
	job = Job("b")
	report.build(run_id, job)

	assert job.to_dict()["message"] == "Writing the Excel file."
