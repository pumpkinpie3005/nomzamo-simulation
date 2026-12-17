"""Checks the study request is validated at the door, in plain words."""

import pytest
from pydantic import ValidationError

from backend.app.db.run_record import RunRecord
from backend.app.services.study_request import StudyRequest
from backend.tests.service_examples import HOUSES, request_data, study_request


def test_a_valid_request_is_accepted_and_the_defaults_fill_the_costs():
	request = study_request()

	assert request.settings.house_count == 4
	assert len(request.houses) == 4
	assert request.costs.pv_rand_per_watt > 0


def test_the_number_of_houses_must_match_the_settings():
	with pytest.raises(ValidationError, match="settings say 4 houses but 3 were given"):
		study_request(houses=HOUSES[:3])


def test_too_many_houses_are_refused_too():
	with pytest.raises(ValidationError, match="settings say 4 houses but 5 were given"):
		study_request(houses=[*HOUSES, HOUSES[0]])


def test_cohorts_are_given_for_every_house_or_for_none():
	mixed = [{**HOUSES[0], "cohort": "a"}, *HOUSES[1:]]

	with pytest.raises(ValidationError, match="for every house or for none"):
		study_request(houses=mixed)


def test_house_places_must_be_on_the_globe_and_labels_present():
	with pytest.raises(ValidationError):
		study_request(houses=[{**HOUSES[0], "latitude": 95.0}, *HOUSES[1:]])
	with pytest.raises(ValidationError):
		study_request(houses=[{**HOUSES[0], "label": ""}, *HOUSES[1:]])


def test_at_least_one_layout_and_unknown_fields_are_refused():
	with pytest.raises(ValidationError):
		study_request(layouts=[])
	with pytest.raises(ValidationError):
		study_request(colour="red")


def test_locations_follow_the_file_order_and_carry_cohorts_only_when_given():
	plain = study_request().house_locations()
	named = [{**house, "cohort": "a" if n < 2 else "b"} for n, house in enumerate(HOUSES)]
	grouped = study_request(houses=named).house_locations()

	assert plain.labels == ("h0", "h1", "h2", "h3")
	assert plain.cohort_names is None
	assert grouped.cohort_names == ("a", "a", "b", "b")


def test_the_request_survives_a_round_trip_through_json():
	request = study_request()

	assert type(request).model_validate_json(request.model_dump_json()) == request
	assert request_data()["project"] == "Nomzamo"


def test_a_request_can_be_put_back_together_from_a_saved_run():
	original = study_request()
	settings = original.model_dump(mode="json", exclude={"project", "run_name"})
	record = RunRecord(
		project=original.project,
		name=original.run_name,
		settings=settings,
		summary={"headline": "x"},
		software_version="0.1.0",
	)

	assert StudyRequest.from_record(record) == original
