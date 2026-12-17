"""Raised when a run is asked for by an id that the history does not hold."""


class RunNotFoundError(KeyError):
	"""The message names the id, so an engineer can see which run was meant."""

	def __init__(self, run_id):
		# KeyError would show the id in quotes only; a sentence is clearer
		super().__init__(f"There is no saved run with the id {run_id}.")

		return

	def __str__(self):
		# KeyError wraps its message in extra quotes unless this is overridden

		return str(self.args[0])
