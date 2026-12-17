"""Builds the real API with the real history file. Run with: uv run uvicorn backend.app.api.server:create_default_app --factory"""

import os
from pathlib import Path

from backend.app import defaults
from backend.app.api.main import create_app
from backend.app.db.sqlite_result_repository import SqliteResultRepository
from backend.app.services.job_runner import JobRunner
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService

HISTORY_ENVIRONMENT_VARIABLE = (
	"NOMZAMO_HISTORY_DB"  # CONVENTION: lets a server keep its history on a persistent disk
)


def create_default_app(database_path=None):
	# the history file comes from the argument, then the environment, then the default; its folder is made if missing
	path = Path(
		database_path
		or os.environ.get(HISTORY_ENVIRONMENT_VARIABLE)
		or defaults.HISTORY_DATABASE_PATH
	)
	path.parent.mkdir(parents=True, exist_ok=True)
	repository = SqliteResultRepository(path)
	service = StudyService(repository, StudyInputFactory(), StudyPipelineFactory())

	return create_app(repository, JobRunner(), service)
