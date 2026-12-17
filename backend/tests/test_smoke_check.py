"""Checks the smoke check against the real app (fine) and against broken setups (sentences)."""

from types import MappingProxyType

from fastapi.testclient import TestClient

from backend.app.api.server import create_default_app
from backend.app.api.smoke_check import SmokeCheck, main

PAGE = "https://page.example"


def client_for(tmp_path, origins=PAGE):
	environment = {"NOMZAMO_ALLOWED_ORIGINS": origins}

	return TestClient(create_default_app(tmp_path / "history.db", environment))


def test_a_correctly_set_up_server_has_no_problems(tmp_path):
	assert SmokeCheck(client_for(tmp_path), PAGE).problems() == []


def test_a_server_that_does_not_allow_the_page_is_reported(tmp_path):
	problems = SmokeCheck(client_for(tmp_path, "https://elsewhere.example"), PAGE).problems()

	assert problems == ["The server does not allow the page at https://page.example to call it."]


class BrokenClient:
	"""Answers every question with a server error."""

	class Answer:
		status_code = 500
		headers = MappingProxyType({})  # no headers at all

	def get(self, path):
		return self.Answer()

	def options(self, path, headers):
		return self.Answer()


def test_every_problem_is_reported_not_only_the_first():
	problems = SmokeCheck(BrokenClient(), PAGE).problems()

	assert problems == [
		"The health check answered 500, not 200.",
		"The server does not allow the page at https://page.example to call it.",
		"The list of projects answered 500, not 200.",
	]


def test_main_explains_usage_when_the_addresses_are_missing(capsys):
	assert main([]) == 2
	assert "Usage:" in capsys.readouterr().out
