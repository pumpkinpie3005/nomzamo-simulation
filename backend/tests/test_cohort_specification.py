"""Checks one cohort: a share of the houses that all have the same PV and battery."""

import pytest
from pydantic import ValidationError

from backend.app.engine.cohort_specification import CohortSpecification
from backend.app.engine.settings_messages import plain_problems


def make_cohort(**changes):
	settings = {
		"name": "Small system",
		"share_percent": 20.0,
		"pv_rated_peak_watts": 60.0,
		"battery_capacity_watt_hours": 90.0,
	}
	settings.update(changes)

	return CohortSpecification(**settings)


def problems_for(**changes):
	with pytest.raises(ValidationError) as caught:
		make_cohort(**changes)

	return plain_problems(caught.value)


def test_a_valid_cohort_keeps_its_values():
	cohort = make_cohort()

	assert cohort.name == "Small system"
	assert cohort.share_percent == 20.0
	assert cohort.pv_rated_peak_watts == 60.0
	assert cohort.battery_capacity_watt_hours == 90.0


def test_a_cohort_with_no_battery_or_no_panel_is_allowed():
	# some houses may have only one, or neither, before an upgrade
	cohort = make_cohort(pv_rated_peak_watts=0.0, battery_capacity_watt_hours=0.0)

	assert cohort.pv_rated_peak_watts == 0.0


def test_a_share_of_zero_is_rejected():
	assert problems_for(share_percent=0) == ["Share percent must be above 0."]


def test_a_share_above_one_hundred_is_rejected():
	assert problems_for(share_percent=101) == ["Share percent must be at most 100."]


def test_a_negative_panel_size_is_rejected():
	assert problems_for(pv_rated_peak_watts=-1) == ["PV rated peak watts must be at least 0."]


def test_a_negative_battery_size_is_rejected():
	assert problems_for(battery_capacity_watt_hours=-1) == [
		"Battery capacity watt hours must be at least 0."
	]


def test_a_blank_name_is_rejected():
	assert problems_for(name="   ") == ["Name cannot be empty."]


def test_a_cohort_cannot_be_changed_after_it_is_made():
	cohort = make_cohort()

	with pytest.raises(ValidationError):
		cohort.share_percent = 50.0


def test_a_misspelt_setting_is_reported_instead_of_ignored():
	assert problems_for(battery_size=90) == ["Battery size is not a setting this tool knows."]
