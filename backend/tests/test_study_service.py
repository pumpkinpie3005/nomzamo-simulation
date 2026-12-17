"""Runs the service on a small request with calculated sun (an empty cache), and checks what lands in the history."""

import tomllib
from pathlib import Path

import numpy as np
import pytest

from backend.app import defaults
from backend.app.db.sqlite_result_repository import SqliteResultRepository
from backend.app.engine.clear_sky_solar_source import ClearSkySolarSource
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.services.job import Job
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService
from backend.tests.service_examples import study_request


def service(tmp_path):
	repository = SqliteResultRepository(tmp_path / "history.db")
	inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))

	return StudyService(repository, inputs, StudyPipelineFactory()), repository


def test_running_a_request_saves_one_run_with_the_summary_and_the_whole_request(tmp_path):
	study, repository = service(tmp_path)
	request = study_request()
	run_id = study.run(request, Job("j"))
	saved = repository.load(run_id)

	assert saved.project == "Nomzamo"
	assert saved.name == "first look"
	assert saved.software_version == defaults.SOFTWARE_VERSION
	assert saved.summary["headline"]
	assert saved.summary["community"]["house_count"] == 4
	assert saved.settings["settings"]["day_count"] == 2
	assert [layout["name"] for layout in saved.settings["layouts"]] == ["star", "chain"]
	assert "project" not in saved.settings
	assert "run_name" not in saved.settings


def test_the_summary_says_the_sun_was_calculated_when_nothing_is_cached(tmp_path):
	study, repository = service(tmp_path)
	saved = repository.load(study.run(study_request(), Job("j")))

	assert "calculated, not measured" in saved.summary["community"]["solar_source"]


def test_the_job_is_told_each_step_in_order(tmp_path):
	class Recorder(Job):
		def __init__(self):
			super().__init__("j")
			self.lines = []

		def say(self, message):
			self.lines.append(message)

	study, _ = service(tmp_path)
	job = Recorder()
	study.run(study_request(), job)

	assert [line.split(":")[0].rstrip(".") for line in job.lines] == [
		"Building the village",
		"Running the study",
		"Saving the answer",
	]


def test_the_same_request_gives_the_same_saved_summary(tmp_path):
	study, repository = service(tmp_path)
	first = repository.load(study.run(study_request(), Job("a"))).summary
	second = repository.load(study.run(study_request(), Job("b"))).summary

	assert first == second


def test_the_saved_version_matches_the_one_in_pyproject():
	project = tomllib.loads(Path("pyproject.toml").read_text())

	assert project["project"]["version"] == defaults.SOFTWARE_VERSION


def test_a_request_the_engine_cannot_serve_fails_loudly_instead_of_saving_nothing_silently(
	tmp_path,
):
	study, repository = service(tmp_path)
	bad = study_request(layouts=[{"name": "d", "kind": "cluster"}])

	with pytest.raises(ValueError, match="needs a group for every house"):
		study.run(bad, Job("j"))
	assert repository.list_runs("Nomzamo") == []


def test_the_sun_is_worked_out_for_the_centre_of_the_village_not_with_latitude_and_longitude_swapped(
	tmp_path,
):
	request = study_request()
	locations = request.house_locations()
	inputs = StudyInputFactory(PvgisCache(tmp_path / "empty cache")).build(request)
	expected = ClearSkySolarSource.from_defaults_at(
		locations.centre_latitude, locations.centre_longitude
	)
	first_chunk_sun = next(iter(inputs.chunks()))[1][:, 0]

	assert first_chunk_sun == pytest.approx(expected.hourly_factors(inputs.time_axis))
	assert np.any(first_chunk_sun > 0)
