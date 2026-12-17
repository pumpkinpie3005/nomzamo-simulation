"""Checks the run history: what goes in comes out, projects stay apart, and a deleted run takes nothing else."""

from datetime import UTC, datetime, timedelta

import pytest

from backend.app.db.run_not_found_error import RunNotFoundError
from backend.app.db.run_record import RunRecord
from backend.app.db.sqlite_result_repository import SqliteResultRepository

START = datetime(2026, 12, 17, 11, 0, tzinfo=UTC)


class StepClock:
	"""Each call is one minute later than the last, so the order of saving is the order of dates."""

	def __init__(self):
		self._moment = START - timedelta(minutes=1)

	def __call__(self):
		self._moment += timedelta(minutes=1)

		return self._moment


def record(name="first", project="Nomzamo", **changes):
	fields = {
		"project": project,
		"name": name,
		"settings": {"houses": 400, "cohorts": [{"name": "low", "share": 0.6}]},
		"summary": {"saving_rand": 1234.5, "linking_pays": True, "best": None},
		"software_version": "0.1.0",
	}

	return RunRecord(**{**fields, **changes})


@pytest.fixture
def repository(tmp_path):
	return SqliteResultRepository(tmp_path / "history.db", clock=StepClock())


def test_a_saved_run_comes_back_exactly_as_it_went_in_with_an_id_and_a_date(repository):
	saved = repository.save(record())
	loaded = repository.load(saved.run_id)

	assert loaded == saved
	assert loaded.created_at == START
	assert loaded.settings["cohorts"][0]["share"] == 0.6
	assert loaded.summary["best"] is None
	assert loaded.summary["linking_pays"] is True


def test_every_save_gets_its_own_id_even_for_identical_records(repository):
	first = repository.save(record())
	second = repository.save(record())

	assert first.run_id != second.run_id


def test_runs_are_listed_newest_first_and_only_for_their_own_project(repository):
	oldest = repository.save(record("oldest"))
	repository.save(record("other village", project="Elsewhere"))
	newest = repository.save(record("newest"))

	assert [run.run_id for run in repository.list_runs("Nomzamo")] == [newest.run_id, oldest.run_id]
	assert [run.name for run in repository.list_runs("Elsewhere")] == ["other village"]
	assert repository.list_runs("Nowhere") == []


def test_deleting_one_run_leaves_the_others(repository):
	keep = repository.save(record("keep"))
	drop = repository.save(record("drop"))
	repository.delete(drop.run_id)

	assert [run.run_id for run in repository.list_runs("Nomzamo")] == [keep.run_id]
	assert repository.load(keep.run_id) == keep
	with pytest.raises(RunNotFoundError):
		repository.load(drop.run_id)


def test_renaming_changes_only_the_name(repository):
	saved = repository.save(record())
	renamed = repository.rename(saved.run_id, "better name")

	assert renamed.name == "better name"
	assert renamed.settings == saved.settings
	assert renamed.created_at == saved.created_at
	assert repository.load(saved.run_id).name == "better name"


def test_a_blank_new_name_is_refused_and_the_old_name_stays(repository):
	saved = repository.save(record())

	with pytest.raises(ValueError, match="cannot be blank"):
		repository.rename(saved.run_id, "  ")
	assert repository.load(saved.run_id).name == "first"


def test_an_unknown_id_is_an_error_for_load_rename_and_delete(repository):
	with pytest.raises(RunNotFoundError, match="no saved run with the id nope"):
		repository.load("nope")
	with pytest.raises(RunNotFoundError):
		repository.rename("nope", "x")
	with pytest.raises(RunNotFoundError):
		repository.delete("nope")


def test_history_survives_closing_and_reopening_the_file(tmp_path):
	path = tmp_path / "history.db"
	saved = SqliteResultRepository(path).save(record())

	assert SqliteResultRepository(path).load(saved.run_id) == saved


def test_values_that_cannot_be_stored_as_json_are_refused_with_a_message(repository):
	with pytest.raises(ValueError, match="summary can only hold plain numbers"):
		repository.save(record(summary={"loss": float("nan")}))
	with pytest.raises(ValueError, match="settings can only hold plain numbers"):
		repository.save(record(settings={"when": START}))
	assert repository.list_runs("Nomzamo") == []


def test_without_a_test_clock_runs_are_dated_now_in_utc(tmp_path):
	before = datetime.now(UTC)
	saved = SqliteResultRepository(tmp_path / "history.db").save(record())

	assert before <= saved.created_at <= datetime.now(UTC)
	assert saved.created_at.utcoffset() == timedelta(0)


def test_projects_are_listed_by_name_with_their_run_counts(repository):
	assert repository.list_projects() == []

	repository.save(record("a", project="Nomzamo"))
	repository.save(record("b", project="Nomzamo"))
	repository.save(record("c", project="Alpha"))

	assert repository.list_projects() == [("Alpha", 1), ("Nomzamo", 2)]


def test_deleting_the_last_run_of_a_project_removes_it_from_the_list(repository):
	only = repository.save(record("a", project="Alpha"))
	repository.delete(only.run_id)

	assert repository.list_projects() == []
