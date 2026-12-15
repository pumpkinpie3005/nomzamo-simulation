"""Checks the shared upload error, and that each kind of file names itself in the message."""

import pytest

from backend.app.engine.demand_file_error import DemandFileError
from backend.app.engine.file_problems_error import FileProblemsError


def test_the_message_names_the_kind_of_file():
	assert str(FileProblemsError(["x"], "location")).startswith("The location file has problems:")


def test_a_demand_error_is_a_file_problems_error_that_says_demand():
	error = DemandFileError(["x"])

	assert isinstance(error, FileProblemsError)
	assert str(error).startswith("The demand file has problems:")


def test_a_caller_can_catch_every_kind_of_upload_error_at_once():
	with pytest.raises(FileProblemsError):
		raise DemandFileError(["x"])
