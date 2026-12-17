"""Builds the real API with the real history file. Run with: uv run uvicorn backend.app.api.server:create_default_app --factory"""

import os
from pathlib import Path

from backend.app.api.main import create_app
from backend.app.api.server_settings import HISTORY_ENVIRONMENT_VARIABLE, ServerSettings
from backend.app.db.sqlite_result_repository import SqliteResultRepository
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.reporting.excel_report_writer import ExcelReportWriter
from backend.app.reporting.zipped_house_csv import ZippedHouseCsv
from backend.app.services.house_csv_service import HouseCsvService
from backend.app.services.job_runner import JobRunner
from backend.app.services.report_service import ReportService
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService

__all__ = ["HISTORY_ENVIRONMENT_VARIABLE", "create_default_app"]


def create_default_app(database_path=None, environment=None):
	# the history file comes from the argument, then the environment, then the default; its folder is made if missing
	settings = ServerSettings(os.environ if environment is None else environment)
	path = Path(database_path or settings.history_path())
	path.parent.mkdir(parents=True, exist_ok=True)
	repository = SqliteResultRepository(path)
	inputs = StudyInputFactory(PvgisCache(settings.cache_directory()))
	service = StudyService(repository, inputs, StudyPipelineFactory())
	reports = ReportService(
		repository, inputs, StudyPipelineFactory(), ExcelReportWriter(), settings.report_folder()
	)

	house_files = HouseCsvService(
		repository, inputs, StudyPipelineFactory(), ZippedHouseCsv(), settings.report_folder()
	)

	return create_app(
		repository,
		JobRunner(),
		service,
		allowed_origins=settings.allowed_origins(),
		report_service=reports,
		house_csv_service=house_files,
	)
