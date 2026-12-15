"""Checks the appliance ownership shares of a cohort: some houses have a fridge or a TV, some do not."""

import pytest
from pydantic import ValidationError

from backend.app import defaults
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


def test_ownership_shares_default_to_the_placeholders_in_the_defaults_file():
	cohort = make_cohort()

	assert cohort.fridge_ownership_percent == defaults.DEFAULT_FRIDGE_OWNERSHIP_PERCENT
	assert cohort.tv_ownership_percent == defaults.DEFAULT_TV_OWNERSHIP_PERCENT


def test_ownership_shares_can_be_set_per_cohort():
	cohort = make_cohort(fridge_ownership_percent=80.0, tv_ownership_percent=0.0)

	assert cohort.fridge_ownership_percent == 80.0
	assert cohort.tv_ownership_percent == 0.0


def test_a_share_above_one_hundred_percent_is_rejected():
	with pytest.raises(ValidationError) as caught:
		make_cohort(fridge_ownership_percent=120.0)

	assert plain_problems(caught.value) == ["Fridge ownership percent must be at most 100."]


def test_a_negative_share_is_rejected():
	with pytest.raises(ValidationError) as caught:
		make_cohort(tv_ownership_percent=-5.0)

	assert plain_problems(caught.value) == ["TV ownership percent must be at least 0."]
