"""Checks that a saved run can be repeated into a zip of every house's hours."""

import zipfile

import pandas as pd
import pytest

from backend.app.db.run_not_found_error import RunNotFoundError
from backend.app.db.sqlite_result_repository import SqliteResultRepository
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.reporting.zipped_house_csv import ZippedHouseCsv
from backend.app.services.house_csv_service import HouseCsvService
from backend.app.services.job import Job
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService
from backend.tests.service_examples import study_request


def services(tmp_path):
	repository = SqliteResultRepository(tmp_path / "history.db")
	inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))
	study = StudyService(repository, inputs, StudyPipelineFactory())
	csv = HouseCsvService(
		repository,
		inputs,
		StudyPipelineFactory(),
		ZippedHouseCsv(houses_per_pass=3),
		tmp_path / "out",
	)

	return study, csv


def test_the_zip_holds_one_file_per_house_and_the_village(tmp_path):
	study, csv = services(tmp_path)
	run_id = study.run(study_request(), Job("a"))

	assert csv.build(run_id, Job("b")) == run_id
	with zipfile.ZipFile(csv.zip_path(run_id)) as archive:
		names = archive.namelist()
		village = pd.read_csv(archive.open("village_hourly.csv"))

	assert sorted(names) == [f"house_{n}_hourly.csv" for n in range(1, 5)] + ["village_hourly.csv"]
	assert len(village) == 43


def test_the_zip_is_named_after_the_run_inside_the_folder(tmp_path):
	study, csv = services(tmp_path)
	run_id = study.run(study_request(), Job("a"))

	assert csv.zip_path(run_id) == tmp_path / "out" / f"{run_id}-houses.zip"


def test_an_unknown_run_is_an_error_not_a_path(tmp_path):
	_, csv = services(tmp_path)

	with pytest.raises(RunNotFoundError):
		csv.zip_path("../../etc/passwd")
	with pytest.raises(RunNotFoundError):
		csv.build("nope", Job("b"))


def test_the_last_progress_line_says_the_files_are_being_written(tmp_path):
	study, csv = services(tmp_path)
	run_id = study.run(study_request(), Job("a"))
	job = Job("b")
	csv.build(run_id, job)

	assert job.to_dict()["message"] == "Writing one CSV file for every house."
