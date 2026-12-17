"""Checks building and downloading the zip of every house over HTTP."""

import zipfile
from io import BytesIO

from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.reporting.zipped_house_csv import ZippedHouseCsv
from backend.app.services.house_csv_service import HouseCsvService
from backend.app.services.job import Job
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService
from backend.tests.api_examples import make_client
from backend.tests.service_examples import study_request


def csv_builder(tmp_path):
	# the real service writing into a temporary folder
	def build(repository):
		inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))

		return HouseCsvService(
			repository, inputs, StudyPipelineFactory(), ZippedHouseCsv(), tmp_path / "out"
		)

	return build


def real_run(tmp_path, repository):
	# a run saved by the real study service, so the export can repeat it
	inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))

	return StudyService(repository, inputs, StudyPipelineFactory()).run(study_request(), Job("a"))


def test_the_files_are_built_by_a_job_and_then_downloaded_as_a_zip(tmp_path):
	client, repository, runner = make_client(tmp_path, csv_builder=csv_builder(tmp_path))
	run_id = real_run(tmp_path, repository)
	before = client.get(f"/runs/{run_id}/houses.zip")
	started = client.post(f"/runs/{run_id}/houses")
	runner.get(started.json()["job_id"]).wait(60.0)
	job = client.get(started.json()["status_url"]).json()
	download = client.get(f"/runs/{run_id}/houses.zip")

	assert before.status_code == 404
	assert "have not been built yet" in before.json()["detail"]
	assert started.status_code == 202
	assert job["status"] == "done"
	assert download.headers["content-type"] == "application/zip"
	assert "village_hourly.csv" in zipfile.ZipFile(BytesIO(download.content)).namelist()


def test_an_unknown_run_is_404_for_building_and_downloading(tmp_path):
	client, _, _ = make_client(tmp_path, csv_builder=csv_builder(tmp_path))

	assert client.post("/runs/nope/houses").status_code == 404
	assert client.get("/runs/nope/houses.zip").status_code == 404


def test_the_routes_are_absent_when_no_service_is_given(tmp_path):
	client, _, _ = make_client(tmp_path)

	assert client.post("/runs/any/houses").json() == {"detail": "Not Found"}


def test_the_real_server_has_the_house_file_routes(tmp_path):
	from fastapi.testclient import TestClient

	from backend.app.api.server import create_default_app

	client = TestClient(create_default_app(tmp_path / "history.db", {}))

	assert client.post("/runs/nope/houses").json() == {
		"detail": "There is no saved run with the id nope."
	}
