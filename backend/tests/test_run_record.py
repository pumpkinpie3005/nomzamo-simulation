"""Checks the saved-run record: blank text is refused, and a record never changes in place."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from backend.app.db.result_repository import ResultRepository
from backend.app.db.run_not_found_error import RunNotFoundError
from backend.app.db.run_record import RunRecord


def record(**changes):
	fields = {
		"project": "Nomzamo",
		"name": "first try",
		"settings": {"houses": 400},
		"summary": {"saving": 1.5},
		"software_version": "0.1.0",
	}

	return RunRecord(**{**fields, **changes})


def test_a_new_record_has_no_id_and_no_date_yet():
	assert record().run_id is None
	assert record().created_at is None


def test_text_is_trimmed_and_blank_text_is_refused():
	assert record(name="  first try  ").name == "first try"
	for field in ("project", "name", "software_version"):
		with pytest.raises(ValidationError, match="cannot be blank"):
			record(**{field: "   "})


def test_giving_a_record_an_identity_returns_a_new_record_and_leaves_the_old_one():
	original = record()
	moment = datetime(2026, 12, 17, 11, 0)
	saved = original.with_identity("abc", moment)

	assert saved.run_id == "abc"
	assert saved.created_at == moment
	assert original.run_id is None


def test_renaming_returns_a_new_record_and_checks_the_name():
	renamed = record().renamed("second try")

	assert renamed.name == "second try"
	assert record().name == "first try"
	with pytest.raises(ValidationError):
		record().renamed("")


def test_a_record_cannot_be_changed_in_place():
	with pytest.raises(ValidationError):
		record().name = "other"


def test_an_unknown_field_is_refused():
	with pytest.raises(ValidationError):
		record(colour="red")


def test_the_not_found_message_names_the_id_without_extra_quotes():
	assert str(RunNotFoundError("xyz")) == "There is no saved run with the id xyz."


def test_the_repository_interface_cannot_be_used_directly():
	with pytest.raises(TypeError):
		ResultRepository()
