"""Raised when a job is asked for by an id the runner does not know."""


class JobNotFoundError(KeyError):
	"""The message names the id, so the caller can see which job was meant."""

	def __init__(self, job_id):
		# KeyError would show the id in quotes only; a sentence is clearer
		super().__init__(f"There is no job with the id {job_id}.")

		return

	def __str__(self):
		# KeyError wraps its message in extra quotes unless this is overridden

		return str(self.args[0])
