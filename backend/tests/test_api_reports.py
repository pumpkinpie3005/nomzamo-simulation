"""Checks building and downloading the Excel report over HTTP."""

from io import BytesIO

from openpyxl import load_workbook

from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.reporting.excel_report_writer import ExcelReportWriter
from backend.app.services.job import Job
from backend.app.services.report_service import ReportService
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService
from backend.tests.api_examples import make_client, save_run
from backend.tests.service_examples import study_request


def report_builder(tmp_path):
	# the real report service writing into a temporary folder
	def build(repository):
		inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))

		return ReportService(
			repository, inputs, StudyPipelineFactory(), ExcelReportWriter(), tmp_path / "reports"
		)

	return build


def real_run(tmp_path, repository):
	# a run saved by the real study service, so the report can repeat it
	inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))

	return StudyService(repository, inputs, StudyPipelineFactory()).run(study_request(), Job("a"))


def test_a_report_is_built_by_a_job_and_then_downloaded_as_an_excel_file(tmp_path):
	client, repository, runner = make_client(tmp_path, report_builder=report_builder(tmp_path))
	run_id = real_run(tmp_path, repository)
	before = client.get(f"/runs/{run_id}/report.xlsx")
	started = client.post(f"/runs/{run_id}/report")
	runner.get(started.json()["job_id"]).wait(60.0)
	job = client.get(started.json()["status_url"]).json()
	download = client.get(f"/runs/{run_id}/report.xlsx")

	assert before.status_code == 404
	assert "has not been built yet" in before.json()["detail"]
	assert started.status_code == 202
	assert job["status"] == "done"
	assert download.headers["content-type"].startswith("application/vnd.openxmlformats")
	assert "Village hourly" in load_workbook(BytesIO(download.content)).sheetnames


def test_an_unknown_run_is_404_for_building_and_downloading(tmp_path):
	client, _, _ = make_client(tmp_path, report_builder=report_builder(tmp_path))

	assert client.post("/runs/nope/report").status_code == 404
	assert client.get("/runs/nope/report.xlsx").status_code == 404


def test_without_a_report_service_there_are_no_report_routes(tmp_path):
	client, repository, _ = make_client(tmp_path)
	run = save_run(repository)

	assert client.post(f"/runs/{run.run_id}/report").status_code == 404
