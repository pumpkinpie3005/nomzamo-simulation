"""Checks the real server wiring: the history file location and a working app, without touching the repo's data folder."""

from fastapi.testclient import TestClient

from backend.app.api.server import HISTORY_ENVIRONMENT_VARIABLE, create_default_app


def test_the_app_made_from_a_path_creates_that_history_file_and_answers(tmp_path):
	path = tmp_path / "deep" / "history.db"
	client = TestClient(create_default_app(path))

	assert client.get("/health").status_code == 200
	assert client.get("/projects/Nomzamo/runs").json() == []
	assert path.is_file()


def test_the_environment_variable_sets_the_history_file_when_no_path_is_given(
	tmp_path, monkeypatch
):
	path = tmp_path / "from_environment.db"
	monkeypatch.setenv(HISTORY_ENVIRONMENT_VARIABLE, str(path))
	create_default_app()

	assert path.is_file()


def test_the_real_server_has_the_report_routes(tmp_path):
	client = TestClient(create_default_app(tmp_path / "history.db"))

	assert client.post("/runs/nope/report").json() == {
		"detail": "There is no saved run with the id nope."
	}


def test_a_host_can_set_the_allowed_web_address_and_the_report_folder(tmp_path):
	environment = {
		"NOMZAMO_ALLOWED_ORIGINS": "https://village.example",
		"NOMZAMO_REPORT_DIR": str(tmp_path / "reports"),
		"NOMZAMO_CACHE_DIR": str(tmp_path / "cache"),
	}
	client = TestClient(create_default_app(tmp_path / "history.db", environment))
	allowed = client.options(
		"/health",
		headers={"Origin": "https://village.example", "Access-Control-Request-Method": "GET"},
	)
	refused = client.options(
		"/health",
		headers={"Origin": "https://other.example", "Access-Control-Request-Method": "GET"},
	)

	assert allowed.headers["access-control-allow-origin"] == "https://village.example"
	assert "access-control-allow-origin" not in refused.headers
