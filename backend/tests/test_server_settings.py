"""Checks that a host can set the server's files and allowed web addresses, and that defaults apply otherwise."""

from backend.app import defaults
from backend.app.api.server_settings import (
	CACHE_ENVIRONMENT_VARIABLE,
	HISTORY_ENVIRONMENT_VARIABLE,
	ORIGINS_ENVIRONMENT_VARIABLE,
	REPORT_ENVIRONMENT_VARIABLE,
	ServerSettings,
)


def test_defaults_apply_when_nothing_is_set():
	settings = ServerSettings({})

	assert settings.history_path() == defaults.HISTORY_DATABASE_PATH
	assert settings.report_folder() == defaults.REPORT_FOLDER
	assert settings.cache_directory() == defaults.CACHE_DIRECTORY
	assert settings.allowed_origins() == defaults.ALLOWED_ORIGINS


def test_values_from_the_environment_win():
	settings = ServerSettings(
		{
			HISTORY_ENVIRONMENT_VARIABLE: "/disk/history.db",
			REPORT_ENVIRONMENT_VARIABLE: "/disk/reports",
			CACHE_ENVIRONMENT_VARIABLE: "/disk/cache",
		}
	)

	assert settings.history_path() == "/disk/history.db"
	assert settings.report_folder() == "/disk/reports"
	assert settings.cache_directory() == "/disk/cache"


def test_empty_values_count_as_not_set():
	settings = ServerSettings(
		{
			HISTORY_ENVIRONMENT_VARIABLE: "",
			REPORT_ENVIRONMENT_VARIABLE: "",
			CACHE_ENVIRONMENT_VARIABLE: "",
			ORIGINS_ENVIRONMENT_VARIABLE: "",
		}
	)

	assert settings.history_path() == defaults.HISTORY_DATABASE_PATH
	assert settings.report_folder() == defaults.REPORT_FOLDER
	assert settings.cache_directory() == defaults.CACHE_DIRECTORY
	assert settings.allowed_origins() == defaults.ALLOWED_ORIGINS


def test_allowed_origins_are_split_on_commas_and_trimmed():
	settings = ServerSettings(
		{ORIGINS_ENVIRONMENT_VARIABLE: " https://a.example , ,https://b.example "}
	)

	assert settings.allowed_origins() == ("https://a.example", "https://b.example")
