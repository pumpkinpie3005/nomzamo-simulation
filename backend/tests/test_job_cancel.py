"""Checks cancelling a background job: while waiting, while running, after it ended, and an unknown id."""

import threading

import pytest

from backend.app.services.job import CANCELLED, DONE, QUEUED, RUNNING, Job
from backend.app.services.job_not_found_error import JobNotFoundError
from backend.app.services.job_runner import JobRunner

WAIT = 5.0  # seconds a test waits before giving up


def test_asking_a_running_job_to_stop_sets_its_token_and_says_so():
	job = Job("j")
	job.mark_running()
	job.request_cancel()

	assert job.cancel_token.is_cancelled
	assert job.to_dict()["status"] == RUNNING  # it only stops when the study reaches a safe point
	assert job.to_dict()["message"] == "Stopping the study."


def test_a_cancelled_job_ends_with_its_own_status_and_no_run():
	job = Job("j")
	job.mark_running()
	job.mark_cancelled()

	assert job.to_dict()["status"] == CANCELLED
	assert job.to_dict()["message"] == "Stopped. Nothing was saved."
	assert job.to_dict()["run_id"] is None
	assert job.wait(0.01)


def test_a_finished_job_cannot_be_cancelled_afterwards():
	job = Job("j")
	job.mark_done("r1")
	job.request_cancel()

	assert job.cancel_token.is_cancelled is False
	assert job.to_dict()["status"] == DONE
	assert job.to_dict()["message"] == "Finished."


def test_a_study_that_stops_at_a_safe_point_becomes_a_cancelled_job():
	runner = JobRunner()
	started = threading.Event()

	def work(job):
		started.set()
		while True:
			job.cancel_token.raise_if_cancelled()

	job = runner.submit(work)
	assert started.wait(WAIT)
	runner.cancel(job.job_id)

	assert job.wait(WAIT)
	assert job.to_dict()["status"] == CANCELLED
	assert job.to_dict()["error"] is None
	runner.shutdown()


def test_a_job_cancelled_while_it_waits_its_turn_never_starts():
	runner = JobRunner()
	release = threading.Event()
	ran = []
	first = runner.submit(lambda job: release.wait(WAIT) and "r1")
	second = runner.submit(lambda job: ran.append("second") or "r2")
	assert second.to_dict()["status"] == QUEUED
	runner.cancel(second.job_id)
	release.set()

	assert second.wait(WAIT)
	assert second.to_dict()["status"] == CANCELLED
	assert ran == []
	assert first.wait(WAIT)
	assert first.to_dict()["status"] == DONE
	runner.shutdown()


def test_cancelling_one_job_does_not_touch_another():
	runner = JobRunner(max_workers=2)
	release = threading.Event()
	one = runner.submit(lambda job: release.wait(WAIT) and "r1")
	two = runner.submit(lambda job: release.wait(WAIT) and "r2")
	runner.cancel(one.job_id)
	release.set()

	assert two.wait(WAIT)
	assert two.to_dict()["status"] == DONE
	assert two.cancel_token.is_cancelled is False
	runner.shutdown()


def test_an_unknown_job_cannot_be_cancelled():
	with pytest.raises(JobNotFoundError):
		JobRunner().cancel("nope")


def test_other_errors_are_still_failures_and_not_cancellations():
	runner = JobRunner()

	def work(job):
		raise ValueError("bad")

	job = runner.submit(work)
	job.wait(WAIT)

	assert job.to_dict()["status"] == "failed"
	runner.shutdown()


def test_a_job_that_was_already_cancelled_or_failed_keeps_its_message():
	cancelled = Job("a")
	cancelled.mark_cancelled()
	cancelled.request_cancel()
	failed = Job("b")
	failed.mark_failed("ValueError: bad")
	failed.request_cancel()

	assert cancelled.to_dict()["message"] == "Stopped. Nothing was saved."
	assert failed.to_dict()["message"] == "Stopped with a problem."
