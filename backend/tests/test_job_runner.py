"""Checks background jobs: states, progress messages, failures and unknown ids."""

import threading

import pytest

from backend.app.services.job import DONE, FAILED, QUEUED, RUNNING, Job
from backend.app.services.job_not_found_error import JobNotFoundError
from backend.app.services.job_runner import JobRunner

WAIT = 5.0  # seconds a test waits before giving up


def test_a_new_job_is_queued_with_no_run_and_no_error():
	snapshot = Job("j1").to_dict()

	assert snapshot == {
		"job_id": "j1",
		"status": QUEUED,
		"message": "Waiting to start.",
		"run_id": None,
		"error": None,
	}


def test_a_job_moves_to_running_then_done_with_the_id_of_its_run():
	job = Job("j1")
	job.mark_running("Sizing.")
	job.say("Checking.")

	assert job.to_dict()["status"] == RUNNING
	assert job.to_dict()["message"] == "Checking."
	assert not job.wait(0.01)
	job.mark_done("run-7")

	assert job.to_dict()["status"] == DONE
	assert job.to_dict()["run_id"] == "run-7"
	assert job.wait(0.01)


def test_a_failed_job_keeps_the_reason():
	job = Job("j1")
	job.mark_failed("ValueError: bad")

	assert job.to_dict()["status"] == FAILED
	assert job.to_dict()["error"] == "ValueError: bad"
	assert job.wait(0.01)


def test_the_runner_runs_the_work_and_reports_the_run_id():
	runner = JobRunner()
	job = runner.submit(lambda job: "run-1")

	assert job.wait(WAIT)
	assert runner.get(job.job_id).to_dict()["status"] == DONE
	assert runner.get(job.job_id).to_dict()["run_id"] == "run-1"
	runner.shutdown()


def test_work_can_report_progress_while_it_runs():
	runner = JobRunner()
	started = threading.Event()
	release = threading.Event()

	def work(job):
		job.say("Halfway.")
		started.set()
		release.wait(WAIT)

		return "run-2"

	job = runner.submit(work)
	assert started.wait(WAIT)

	assert runner.get(job.job_id).to_dict()["status"] == RUNNING
	assert runner.get(job.job_id).to_dict()["message"] == "Halfway."
	release.set()
	assert job.wait(WAIT)
	runner.shutdown()


def test_an_error_in_the_work_becomes_a_failed_job_and_the_worker_carries_on():
	runner = JobRunner()

	def broken(job):
		raise ValueError("nothing to size")

	failed = runner.submit(broken)
	assert failed.wait(WAIT)
	later = runner.submit(lambda job: "run-3")

	assert later.wait(WAIT)
	assert runner.get(failed.job_id).to_dict()["error"] == "ValueError: nothing to size"
	assert runner.get(later.job_id).to_dict()["status"] == DONE
	runner.shutdown()


def test_one_worker_runs_jobs_one_at_a_time_in_the_order_given():
	runner = JobRunner(max_workers=1)
	order = []
	first = runner.submit(lambda job: order.append("first") or "r1")
	second = runner.submit(lambda job: order.append("second") or "r2")

	assert first.wait(WAIT) and second.wait(WAIT)
	assert order == ["first", "second"]
	runner.shutdown()


def test_every_job_gets_its_own_id():
	runner = JobRunner()
	jobs = [runner.submit(lambda job: "r") for _ in range(3)]

	assert len({job.job_id for job in jobs}) == 3
	runner.shutdown()


def test_an_unknown_job_id_is_an_error():
	runner = JobRunner()

	with pytest.raises(JobNotFoundError, match="no job with the id nope"):
		runner.get("nope")
	runner.shutdown()


def test_a_second_job_does_not_start_while_the_first_is_still_running():
	runner = JobRunner(max_workers=1)
	release = threading.Event()
	second_started = threading.Event()
	first = runner.submit(lambda job: release.wait(WAIT) and "r1")
	second = runner.submit(lambda job: second_started.set() or "r2")

	assert not second_started.wait(0.2)
	assert runner.get(second.job_id).to_dict()["status"] == QUEUED
	release.set()
	assert first.wait(WAIT) and second.wait(WAIT)
	runner.shutdown()
