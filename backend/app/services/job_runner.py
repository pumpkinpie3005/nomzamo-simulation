"""Runs study jobs on worker threads, so a long study never holds up the web page (T28, D19)."""

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from backend.app.engine.cancel_token import StudyCancelled
from backend.app.services.job import Job
from backend.app.services.job_not_found_error import JobNotFoundError


class JobRunner:
	"""One worker by default: studies are heavy, so they take turns instead of fighting over the processor."""

	def __init__(self, max_workers=1):
		# the pool is made once; jobs are remembered by id so the page can ask how one is going
		self._pool = ThreadPoolExecutor(max_workers=max_workers)
		self._jobs = {}
		self._lock = threading.Lock()

		return

	def submit(self, work):
		# work is a function that takes the job and returns the id of the saved run
		job = Job(uuid.uuid4().hex)
		with self._lock:
			self._jobs[job.job_id] = job

		self._pool.submit(self._run, job, work)

		return job

	def get(self, job_id):
		# an unknown id is an error, never an empty answer
		with self._lock:
			if job_id not in self._jobs:
				raise JobNotFoundError(job_id)

			return self._jobs[job_id]

	def cancel(self, job_id):
		# asks the job to stop; an unknown id is an error and a finished job is left alone
		job = self.get(job_id)
		job.request_cancel()

		return job

	def shutdown(self):
		# waits for running jobs, then stops the workers

		self._pool.shutdown(wait=True)

		return

	@staticmethod
	def _run(job, work):
		# any error becomes the job's failure message; nothing escapes to kill the worker
		if job.cancel_token.is_cancelled:
			job.mark_cancelled()  # stopped while it was still waiting its turn

			return

		job.mark_running()
		try:
			job.mark_done(work(job))
		except StudyCancelled:
			job.mark_cancelled()
		except Exception as problem:  # noqa: BLE001  a study can fail in many ways; each is reported, none is hidden
			job.mark_failed(f"{type(problem).__name__}: {problem}")

		return
