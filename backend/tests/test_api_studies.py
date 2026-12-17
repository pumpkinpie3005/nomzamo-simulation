"""Checks starting a study over HTTP and following its job to the saved answer."""

from backend.app import defaults
from backend.app.engine.pvgis_cache import PvgisCache
from backend.app.services.study_input_factory import StudyInputFactory
from backend.app.services.study_pipeline_factory import StudyPipelineFactory
from backend.app.services.study_service import StudyService
from backend.tests.api_examples import WAIT, make_client
from backend.tests.service_examples import HOUSES, request_data


def test_health_says_ok_and_gives_the_version(tmp_path):
	client, _, _ = make_client(tmp_path)

	assert client.get("/health").json() == {"status": "ok", "version": defaults.SOFTWARE_VERSION}


def test_starting_a_study_returns_202_and_a_job_that_ends_with_a_saved_run(tmp_path):
	client, repository, runner = make_client(tmp_path)
	started = client.post("/studies", json=request_data())
	job_id = started.json()["job_id"]

	assert started.status_code == 202
	assert started.json()["status_url"] == f"/jobs/{job_id}"
	assert runner.get(job_id).wait(WAIT)
	job = client.get(f"/jobs/{job_id}").json()
	assert job["status"] == "done"
	assert repository.load(job["run_id"]).name == "first look"
	assert client.get(f"/runs/{job['run_id']}").json()["summary"] == {"headline": "A fake answer."}


def test_a_study_that_fails_shows_the_reason_in_its_job(tmp_path):
	client, _, runner = make_client(tmp_path, fail=True)
	job_id = client.post("/studies", json=request_data()).json()["job_id"]
	runner.get(job_id).wait(WAIT)
	job = client.get(f"/jobs/{job_id}").json()

	assert job["status"] == "failed"
	assert job["error"] == "ValueError: the study could not be run"
	assert job["run_id"] is None


def test_a_bad_request_is_refused_with_422_and_no_job_is_made(tmp_path):
	client, repository, _ = make_client(tmp_path)
	response = client.post("/studies", json=request_data(houses=HOUSES[:3]))

	assert response.status_code == 422
	assert "settings say 4 houses but 3 were given" in response.text
	assert repository.list_runs("Nomzamo") == []


def test_an_unknown_job_is_404_with_a_plain_sentence(tmp_path):
	client, _, _ = make_client(tmp_path)
	response = client.get("/jobs/nope")

	assert response.status_code == 404
	assert response.json() == {"detail": "There is no job with the id nope."}


def test_the_web_page_address_is_allowed_to_call_the_api_and_others_are_not(tmp_path):
	client, _, _ = make_client(tmp_path)
	allowed = client.get("/health", headers={"Origin": defaults.ALLOWED_ORIGINS[0]})
	other = client.get("/health", headers={"Origin": "http://evil.example"})

	assert allowed.headers["access-control-allow-origin"] == defaults.ALLOWED_ORIGINS[0]
	assert "access-control-allow-origin" not in other.headers


def real_service(tmp_path):
	# the real study service, with calculated sun so no test needs the internet
	def build(repository):
		factory = StudyInputFactory(PvgisCache(tmp_path / "empty cache"))

		return StudyService(repository, factory, StudyPipelineFactory())

	return build


def test_a_real_study_started_over_http_ends_with_a_saved_answer_that_can_be_opened(tmp_path):
	client, _, runner = make_client(tmp_path, real_service(tmp_path))
	job_id = client.post("/studies", json=request_data()).json()["job_id"]
	runner.get(job_id).wait(60.0)
	job = client.get(f"/jobs/{job_id}").json()
	opened = client.get(f"/runs/{job['run_id']}").json()

	assert job["status"] == "done"
	assert job["error"] is None
	assert opened["summary"]["headline"]
	assert opened["settings"]["settings"]["house_count"] == 4
	assert client.get("/projects/Nomzamo/runs").json()[0]["run_id"] == job["run_id"]
