"""Checks that a cancelled study saves nothing and a cancelled report writes no file."""

import pytest

from backend.app.db.sqlite_result_repository import SqliteResultRepository
from backend.app.engine.cancel_token import StudyCancelled
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.reporting.excel_report_writer import ExcelReportWriter
from backend.app.services.job import Job
from backend.app.services.report_service import ReportService
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService
from backend.tests.service_examples import study_request


class CancellingFactory:
	"""Builds a pipeline that asks the job to stop while it is working, then hands back an empty answer."""

	def __init__(self, job):
		self._job = job

	def build(self, costs, bus_voltage_volts):
		job = self._job

		class Pipeline:
			def run(self, inputs, layouts, token):
				assert token is job.cancel_token
				job.request_cancel()

				return object()

		return Pipeline()


def make(tmp_path, factory=None):
	repository = SqliteResultRepository(tmp_path / "history.db")
	inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))

	return repository, inputs, factory or StudyPipelineFactory()


def test_a_study_cancelled_before_it_starts_builds_and_saves_nothing(tmp_path):
	repository, inputs, factory = make(tmp_path)
	job = Job("j")
	job.request_cancel()

	with pytest.raises(StudyCancelled):
		StudyService(repository, inputs, factory).run(study_request(), job)

	assert repository.list_runs("Nomzamo") == []
	assert (
		job.to_dict()["message"] == "Stopping the study."
	)  # it never got as far as saying "Building the village."


def test_a_stop_asked_for_while_the_pipeline_works_saves_nothing(tmp_path):
	job = Job("j")
	repository, inputs, _ = make(tmp_path)

	with pytest.raises(StudyCancelled):
		StudyService(repository, inputs, CancellingFactory(job)).run(study_request(), job)

	assert repository.list_runs("Nomzamo") == []


def test_a_report_stopped_while_it_is_built_writes_no_file(tmp_path):
	repository, inputs, real = make(tmp_path)
	run_id = StudyService(repository, inputs, real).run(study_request(), Job("a"))
	job = Job("b")
	report = ReportService(
		repository, inputs, CancellingFactory(job), ExcelReportWriter(), tmp_path / "reports"
	)

	with pytest.raises(StudyCancelled):
		report.build(run_id, job)

	assert not report.report_path(run_id).exists()


def test_the_real_pipeline_receives_the_jobs_token(tmp_path):
	repository, inputs, real = make(tmp_path)
	job = Job("j")
	job.mark_running()
	StudyService(repository, inputs, real).run(study_request(), job)

	assert job.cancel_token.is_cancelled is False
	assert len(repository.list_runs("Nomzamo")) == 1
