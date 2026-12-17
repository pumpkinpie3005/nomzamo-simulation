"""Checks the Render blueprint against the real code, so a rename cannot silently break a deployment."""

import importlib
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from backend.app.api.server_settings import ORIGINS_ENVIRONMENT_VARIABLE

BLUEPRINT = yaml.safe_load((Path(__file__).parents[2] / "render.yaml").read_text())


def service(name):
	return next(item for item in BLUEPRINT["services"] if item["name"] == name)


def test_the_start_command_names_a_real_app_factory():
	command = service("nomzamo-api")["startCommand"]
	target = next(word for word in command.split() if ":" in word)
	module_name, factory_name = target.split(":")

	assert hasattr(importlib.import_module(module_name), factory_name)
	assert "--factory" in command
	assert "$PORT" in command


def test_the_health_check_path_is_answered_by_the_real_app(tmp_path):
	from backend.app.api.server import create_default_app

	path = service("nomzamo-api")["healthCheckPath"]
	client = TestClient(create_default_app(tmp_path / "history.db", {}))

	assert client.get(path).status_code == 200


def test_the_api_is_told_which_web_address_may_call_it():
	keys = [variable["key"] for variable in service("nomzamo-api")["envVars"]]

	assert ORIGINS_ENVIRONMENT_VARIABLE in keys


def test_the_page_is_built_with_the_api_address_and_published_from_dist():
	page = service("nomzamo-web")
	keys = [variable["key"] for variable in page["envVars"]]

	assert page["runtime"] == "static"
	assert page["rootDir"] == "frontend"
	assert page["staticPublishPath"] == "dist"
	assert "VITE_API_URL" in keys
	assert "npm run build" in page["buildCommand"]


def test_the_api_service_installs_exactly_what_the_lock_file_says():
	assert "--frozen" in service("nomzamo-api")["buildCommand"]
