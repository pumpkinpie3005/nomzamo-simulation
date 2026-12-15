"""Checks the top-level settings for one study, and that bad input gets plain messages."""

import datetime

import pytest
from pydantic import ValidationError

from backend.app import defaults
from backend.app.engine.settings_messages import plain_problems
from backend.app.engine.study_settings import StudySettings

START_DATE = datetime.date(2025, 1, 1)


def cohort(name, share_percent):
	# a plain dictionary, the way the web page will send it
	return {
		"name": name,
		"share_percent": share_percent,
		"pv_rated_peak_watts": 60.0,
		"battery_capacity_watt_hours": 90.0,
	}


def make_settings(**changes):
	settings = {
		"community_name": "Nomzamo",
		"house_count": 400,
		"cohorts": [cohort("Small", 60.0), cohort("Large", 40.0)],
		"start_date": START_DATE,
	}
	settings.update(changes)

	return StudySettings(**settings)


def problems_for(**changes):
	with pytest.raises(ValidationError) as caught:
		make_settings(**changes)

	return plain_problems(caught.value)


def test_valid_settings_fill_in_defaults_for_everything_not_given():
	settings = make_settings()

	assert settings.day_count == defaults.DEFAULT_SIMULATION_DAYS
	assert settings.seed == defaults.DEFAULT_RANDOM_SEED
	assert settings.time_zone_name == defaults.TIME_ZONE_NAME
	assert settings.allowed_unmet_demand_fraction == defaults.ALLOWED_UNMET_DEMAND_FRACTION
	assert settings.routine_diversity == defaults.DEFAULT_ROUTINE_DIVERSITY
	assert settings.load_size_diversity == defaults.DEFAULT_LOAD_SIZE_DIVERSITY
	assert settings.start_at_first_solar_hour == defaults.START_AT_FIRST_SOLAR_HOUR
	assert (
		settings.tariffs.solar_rand_per_kilowatt_hour
		== defaults.SOLAR_TARIFF_RAND_PER_KILOWATT_HOUR
	)


def test_no_house_worse_off_is_on_unless_the_user_turns_it_off():
	# assumption D7
	assert make_settings().no_house_worse_off is True
	assert make_settings(no_house_worse_off=False).no_house_worse_off is False


def test_cohorts_and_tariffs_can_be_given_as_plain_dictionaries():
	settings = make_settings(tariffs={"solar_rand_per_kilowatt_hour": 1.5})

	assert settings.cohorts[0].name == "Small"
	assert settings.tariffs.solar_rand_per_kilowatt_hour == 1.5


def test_settings_survive_being_saved_and_loaded_as_json():
	# run history stores settings this way so a run can be repeated (assumption G1)
	settings = make_settings(seed=42)

	assert StudySettings.model_validate_json(settings.model_dump_json()) == settings


def test_the_time_axis_covers_the_requested_days_in_local_time():
	settings = make_settings(day_count=7)
	time_axis = settings.time_axis()

	assert time_axis.hour_count == 7 * 24
	assert time_axis.start_date == START_DATE
	assert time_axis.time_zone_name == defaults.TIME_ZONE_NAME


def test_cohort_shares_that_do_not_add_to_one_hundred_are_rejected_with_the_total():
	assert problems_for(cohorts=[cohort("Small", 60.0), cohort("Large", 30.0)]) == [
		"Cohort shares add up to 90%, but they must add up to 100%."
	]


def test_rounding_in_the_shares_is_tolerated():
	thirds = [cohort("A", 33.33), cohort("B", 33.33), cohort("C", 33.34)]

	assert len(make_settings(cohorts=thirds).cohorts) == 3


def test_shares_that_are_a_little_short_are_not_tolerated():
	assert len(problems_for(cohorts=[cohort("A", 33.3), cohort("B", 33.3), cohort("C", 33.3)])) == 1


def test_two_cohorts_with_the_same_name_are_rejected():
	assert problems_for(cohorts=[cohort("Small", 50.0), cohort("Small", 50.0)]) == [
		"Two cohorts are both called 'Small'. Give each cohort its own name."
	]


def test_a_study_needs_at_least_one_cohort():
	assert problems_for(cohorts=[]) == ["Cohorts needs at least 1 entry."]


def test_a_village_needs_at_least_one_house():
	assert problems_for(house_count=0) == ["House count must be at least 1."]


def test_a_study_needs_at_least_one_day():
	assert problems_for(day_count=0) == ["Day count must be at least 1."]


def test_a_diversity_slider_above_one_is_rejected():
	assert problems_for(routine_diversity=1.5) == ["Routine diversity must be at most 1."]
	assert problems_for(load_size_diversity=-0.1) == ["Load size diversity must be at least 0."]


def test_a_negative_seed_is_rejected():
	assert problems_for(seed=-1) == ["Seed must be at least 0."]


def test_the_allowed_unmet_share_must_be_a_fraction():
	assert problems_for(allowed_unmet_demand_fraction=5) == [
		"Allowed unmet demand fraction must be at most 1."
	]


def test_an_unknown_time_zone_is_rejected_with_its_name():
	assert problems_for(time_zone_name="Mars/Olympus") == [
		"'Mars/Olympus' is not a known time zone."
	]


def test_a_bad_cohort_inside_the_list_is_located_by_position():
	bad = cohort("Large", 40.0)
	bad["pv_rated_peak_watts"] = -5

	assert problems_for(cohorts=[cohort("Small", 60.0), bad]) == [
		"Cohorts, item 2, PV rated peak watts must be at least 0."
	]


def test_an_unknown_setting_is_reported_instead_of_ignored():
	assert problems_for(house_cuont=400) == ["House cuont is not a setting this tool knows."]


def test_settings_cannot_be_changed_after_they_are_made():
	with pytest.raises(ValidationError):
		make_settings().house_count = 5
