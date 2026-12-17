"""Checks stopping a study over HTTP."""

import threading

from backend.tests.api_examples import WAIT, make_client, save_run
from backend.tests.service_examples import request_data


class WaitingService:
	"""A study that works until it is asked to stop, like the real one at its safe points."""

	def __init__(self):
		self.started = threading.Event()

	def run(self, request, job):
		self.started.set()
		while True:
			job.cancel_token.raise_if_cancelled()


def test_a_running_study_is_stopped_and_the_job_ends_cancelled_with_no_run(tmp_path):
	waiting = WaitingService()
	client, repository, runner = make_client(tmp_path, lambda repository: waiting)
	job_id = client.post("/studies", json=request_data()).json()["job_id"]
	assert waiting.started.wait(WAIT)
	answer = client.post(f"/jobs/{job_id}/cancel")
	runner.get(job_id).wait(WAIT)
	job = client.get(f"/jobs/{job_id}").json()

	assert answer.status_code == 200
	assert answer.json()["job_id"] == job_id
	assert job["status"] == "cancelled"
	assert job["run_id"] is None
	assert job["error"] is None
	assert repository.list_runs("Nomzamo") == []


def test_cancelling_a_finished_job_changes_nothing(tmp_path):
	client, _, runner = make_client(tmp_path)
	job_id = client.post("/studies", json=request_data()).json()["job_id"]
	runner.get(job_id).wait(WAIT)
	answer = client.post(f"/jobs/{job_id}/cancel").json()

	assert answer["status"] == "done"
	assert answer["message"] == "Finished."


def test_cancelling_an_unknown_job_is_404_with_a_plain_sentence(tmp_path):
	client, _, _ = make_client(tmp_path)
	answer = client.post("/jobs/nope/cancel")

	assert answer.status_code == 404
	assert answer.json() == {"detail": "There is no job with the id nope."}


def test_cancelling_a_report_job_works_the_same_way(tmp_path):
	waiting = WaitingService()

	class Report:
		def report_path(self, run_id):
			return tmp_path / f"{run_id}.xlsx"

		def build(self, run_id, job):
			return waiting.run(None, job)

	client, repository, runner = make_client(tmp_path, report_builder=lambda repository: Report())
	run = save_run(repository)
	job_id = client.post(f"/runs/{run.run_id}/report").json()["job_id"]
	assert waiting.started.wait(WAIT)
	client.post(f"/jobs/{job_id}/cancel")
	runner.get(job_id).wait(WAIT)

	assert client.get(f"/jobs/{job_id}").json()["status"] == "cancelled"
