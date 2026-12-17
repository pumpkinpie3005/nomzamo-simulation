"""One background job: queued, running, then done or failed. Safe to read from the web thread while it runs."""

import threading

from backend.app.engine.cancel_token import CancelToken

QUEUED = "queued"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
CANCELLED = "cancelled"
FINISHED = (DONE, FAILED, CANCELLED)  # states a job never leaves


class Job:
	"""Holds the state of one study run. Every change and every read takes the same lock."""

	def __init__(self, job_id):
		# a new job waits in the queue until a worker picks it up
		self.job_id = job_id
		self._lock = threading.Lock()
		self._status = QUEUED
		self._message = "Waiting to start."
		self._run_id = None
		self._error = None
		self._finished = threading.Event()
		self.cancel_token = CancelToken()  # given to the study, which stops at its next safe point

		return

	def mark_running(self, message="Running."):
		# a worker has started it
		with self._lock:
			self._status = RUNNING
			self._message = message

		return

	def say(self, message):
		# a short progress line, such as the step the study is on
		with self._lock:
			self._message = message

		return

	def mark_done(self, run_id):
		# the answer is saved in the run history under this id
		with self._lock:
			self._status = DONE
			self._message = "Finished."
			self._run_id = run_id

		self._finished.set()

		return

	def mark_failed(self, error_text):
		# the reason is kept in plain words for the engineer
		with self._lock:
			self._status = FAILED
			self._message = "Stopped with a problem."
			self._error = error_text

		self._finished.set()

		return

	def request_cancel(self):
		# asks the study to stop; a job that has already ended is left as it is
		with self._lock:
			if self._status in FINISHED:
				return

			self._message = "Stopping the study."

		self.cancel_token.cancel()

		return

	def mark_cancelled(self):
		# the study stopped at a safe point and saved nothing
		with self._lock:
			self._status = CANCELLED
			self._message = "Stopped. Nothing was saved."

		self._finished.set()

		return

	def wait(self, timeout_seconds):
		# true when the job ended within the time; used by tests and by callers that want to block

		return self._finished.wait(timeout_seconds)

	def to_dict(self):
		# a consistent snapshot of every field, taken under the lock
		with self._lock:
			return {
				"job_id": self.job_id,
				"status": self._status,
				"message": self._message,
				"run_id": self._run_id,
				"error": self._error,
			}
