"""The error raised when an uploaded demand file cannot be used, written for the engineer."""

from backend.app import defaults
from backend.app.engine.file_problems_error import FileProblemsError


class DemandFileError(FileProblemsError):
	"""A demand file problem; the message says 'demand file' so the engineer knows which upload."""

	def __init__(self, problems, max_shown=defaults.MAX_PROBLEMS_SHOWN):
		# same behaviour as every upload error, with the kind of file filled in
		super().__init__(problems, "demand", max_shown)

		return
