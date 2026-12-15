"""Checks that a list of problems turns into one readable message."""

from backend.app.engine.demand_file_error import DemandFileError


def test_every_problem_is_kept_for_the_screen_even_when_the_message_is_short():
	error = DemandFileError([f"Problem {number}" for number in range(8)], max_shown=3)

	assert len(error.problems) == 8
	assert str(error).count("- Problem") == 3


def test_the_message_says_how_many_more_there_are():
	error = DemandFileError([f"Problem {number}" for number in range(8)], max_shown=3)

	assert "...and 5 more." in str(error)


def test_a_short_list_has_no_and_more_line():
	assert "more" not in str(DemandFileError(["Only one"]))


def test_it_can_be_caught_as_an_ordinary_value_error():
	try:
		raise DemandFileError(["x"])
	except ValueError as caught:
		assert caught.problems == ["x"]
