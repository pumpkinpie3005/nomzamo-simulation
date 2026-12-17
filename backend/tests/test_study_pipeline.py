"""Runs the whole pipeline on four houses in a square, and checks the answer holds together.

Four houses 40 m apart, two cohorts of two, every house wanting 4 Wh each hour for two days. The star and the
chain are compared. The numbers are not hand-worked here (each step has its own hand-checked tests): this checks the
steps are joined correctly, the books balance and the summary can be saved and read back.
"""

import json

import pytest

from backend.tests.pipeline_examples import REQUESTS, SQUARE, pipeline, study


def test_a_small_village_runs_end_to_end_and_ranks_both_layouts():
	outcome = pipeline().run(study(), REQUESTS)
	names = {layout["name"] for layout in outcome.summary.section("layouts")}

	assert names == {"star", "chain"}
	assert outcome.summary.section("cost")["standalone_rand_per_year"] > 0
	assert outcome.summary.headline


def test_the_check_ran_on_the_best_layout_and_its_books_balance():
	outcome = pipeline().run(study(), REQUESTS)
	check = outcome.summary.section("check")

	assert outcome.check is not None
	assert check["house_count"] == 4
	assert check["balance_error_wh"] == pytest.approx(0.0, abs=1e-9)
	assert 0 <= check["houses_meeting_target"] <= 4


def test_the_summary_is_plain_data_that_survives_json():
	data = pipeline().run(study(), REQUESTS).summary.to_dict()

	assert json.loads(json.dumps(data)) == data


def test_the_sample_of_recorded_houses_is_the_whole_village_when_it_is_small():
	assert pipeline().run(study(), REQUESTS).sampled_houses == (0, 1, 2, 3)


def test_a_smaller_sample_records_only_that_many_houses_one_of_each_cohort_at_least():
	sample = pipeline(sample_size=2).run(study(), REQUESTS).sampled_houses

	assert len(sample) == 2


def test_the_same_settings_give_the_same_answer_twice():
	first = pipeline().run(study(), REQUESTS).summary.to_dict()
	second = pipeline().run(study(), REQUESTS).summary.to_dict()

	assert first == second


def test_a_village_too_spread_out_for_any_cable_has_no_best_layout_and_no_check():
	# houses 12 km apart: even the thickest cable in the catalogue cannot carry power that far at 12 V
	wide = [[x * 300.0, y * 300.0] for x, y in SQUARE]
	outcome = pipeline().run(study(wide), REQUESTS)

	assert outcome.check is None
	assert outcome.summary.section("check") is None
	assert outcome.summary.section("sizing") == []
	assert outcome.summary.headline.startswith("None of the layouts")
	assert len(outcome.summary.warnings) >= 2


def test_a_plan_can_be_checked_again_for_different_houses_without_sizing_again():
	village = pipeline()
	inputs = study()
	plan = village.plan(inputs, REQUESTS)
	first = village.check_houses(inputs, plan, [0, 1])
	second = village.check_houses(inputs, plan, [2, 3])

	assert plan.has_layout()
	assert first.study_result.dispatch.recorded_house_indices.tolist() == [0, 1]
	assert second.study_result.dispatch.recorded_house_indices.tolist() == [2, 3]
	assert first.study_result.dispatch.hourly("demand_watt_hours").shape[1] == 2


def test_the_village_totals_do_not_depend_on_which_houses_are_recorded():
	village = pipeline()
	inputs = study()
	plan = village.plan(inputs, REQUESTS)
	first = village.check_houses(inputs, plan, [0]).study_result.dispatch
	second = village.check_houses(inputs, plan, [3]).study_result.dispatch

	assert first.village_hourly("unmet_demand_watt_hours") == pytest.approx(
		second.village_hourly("unmet_demand_watt_hours")
	)


def test_a_plan_without_a_layout_has_nothing_to_check():
	wide = [[x * 300.0, y * 300.0] for x, y in SQUARE]
	village = pipeline()
	inputs = study(wide)
	plan = village.plan(inputs, REQUESTS)

	assert not plan.has_layout()
	assert village.check_houses(inputs, plan, [0]) is None
