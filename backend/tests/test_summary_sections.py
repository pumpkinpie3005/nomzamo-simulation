"""Checks the numbers of the summary against the round-number study of summary_examples."""

import json

import numpy as np
import pytest

from backend.app.engine.cable_selection import CableSelection
from backend.app.engine.cable_trial import CableTrial
from backend.app.engine.community_sizing_result import CommunitySizingResult
from backend.app.engine.feasibility_report import FeasibilityReport
from backend.app.engine.layout_cost import LayoutCost
from backend.app.engine.layout_ranking import LayoutRanking
from backend.app.engine.summary_sections import SummarySections
from backend.tests.study_examples import inputs
from backend.tests.summary_examples import SIZING, FakeCheck, ranking, village


def sections(with_check=True):
	study, profiles = village()

	return SummarySections().build(study, profiles, ranking(), FakeCheck() if with_check else None)


def test_the_community_section_says_who_was_studied_and_where_the_sun_came_from():
	assert sections()["community"] == {
		"name": "Test",
		"house_count": 10,
		"day_count": 2,
		"seed": 1,
		"solar_source": "made up for tests",
		"allowed_unmet_fraction": 0.05,
	}


def test_the_cost_section_compares_the_best_layout_with_standing_alone():
	# R200 alone against R150 linked: a saving of R50, a quarter of the cost
	assert sections()["cost"] == {
		"standalone_rand_per_year": 200.0,
		"best_layout": "star",
		"best_total_rand_per_year": 150.0,
		"saving_rand_per_year": 50.0,
		"saving_share": 0.25,
		"linking_pays": True,
	}


def test_layouts_are_listed_buildable_first_with_their_costs_and_reasons():
	star, ring = sections()["layouts"]

	assert star["name"] == "star" and star["buildable"] and star["cable"] == "10 mm2"
	assert star["total_rand_per_year"] == 150.0
	assert star["equipment_rand_per_year"] == 120.0 and star["cable_rand_per_year"] == 30.0
	assert ring["name"] == "ring" and not ring["buildable"]
	assert ring["total_rand_per_year"] is None
	assert ring["failure_reasons"] == ["A cable carries too much."]


def test_sizing_gives_the_panel_and_battery_of_one_house_of_each_cohort():
	assert sections()["sizing"] == [
		{
			"cohort": "a",
			"house_count": 10,
			"standalone_panel_watts": 20.0,
			"standalone_battery_watt_hours": 40.0,
			"linked_panel_watts": 15.0,
			"linked_battery_watt_hours": 30.0,
		}
	]


def test_the_check_section_converts_energy_to_kilowatt_hours():
	assert sections()["check"] == {
		"houses_meeting_target": 9,
		"house_count": 10,
		"unmet_fraction_by_cohort": {"a": 0.07},
		"cohorts_meeting_target": {"a": False},
		"houses_worse_off": 1,
		"unmet_kwh": 3.5,
		"standalone_unmet_kwh": 8.0,
		"energy_sold_kwh": 2.5,
		"cable_loss_kwh": 0.12,
		"balance_error_wh": 0.0,
	}


def test_without_a_check_the_check_section_is_empty():
	assert sections(with_check=False)["check"] is None


def test_every_section_is_plain_data_that_can_be_written_as_json():
	assert json.loads(json.dumps(sections())) == sections()


def test_without_a_buildable_layout_there_is_no_best_and_no_sizing():
	study, profiles = village()
	hopeless = LayoutRanking(200.0, ranking().unbuildable())
	result = SummarySections().build(study, profiles, hopeless, None)

	assert result["cost"]["best_layout"] is None
	assert result["cost"]["saving_rand_per_year"] is None
	assert result["cost"]["saving_share"] is None
	assert result["cost"]["linking_pays"] is False
	assert result["sizing"] == []
	assert SIZING.linked_panel_watts.tolist() == pytest.approx([15.0])


def test_a_village_that_costs_nothing_alone_has_no_saving_share():
	study, profiles = village()
	free = LayoutRanking(0.0, ranking().ranked())
	result = SummarySections().build(study, profiles, free, None)

	assert result["cost"]["saving_share"] is None


def test_each_cohort_gets_its_own_house_count_and_sizes():
	# 6 houses of a and 4 of b, with the linked panels 15 W and 8 W
	study = inputs(day_count=2, shares=(60.0, 40.0), house_count=10)
	two = CommunitySizingResult(
		(6, 4),
		(np.array([15.0, 8.0]), np.array([30.0, 16.0])),
		[9.0, 5.0],
		(np.array([20.0, 10.0]), np.array([40.0, 20.0])),
		[12.0, 7.0],
	)
	passed = CableSelection([CableTrial("10 mm2", 3000.0, FeasibilityReport())])
	best = LayoutRanking(200.0, [LayoutCost("star", 120.0, passed, 30.0, two)])
	rows = SummarySections().build(study, study.cohort_profiles(), best, None)["sizing"]

	assert [row["house_count"] for row in rows] == [6, 4]
	assert [row["linked_panel_watts"] for row in rows] == [15.0, 8.0]
	assert [row["standalone_battery_watt_hours"] for row in rows] == [40.0, 20.0]
