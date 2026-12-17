"""Checks the gap figures by hand: standalone 100 Wh unmet, rules 60 Wh, ideal 20 Wh."""

import pytest

from backend.app.engine.benchmark_gap import BenchmarkGap

GAP = BenchmarkGap([60.0, 40.0], [40.0, 20.0], [10.0, 10.0])


def test_the_gap_is_what_the_rules_leave_beyond_the_ideal():
	assert GAP.gap_watt_hours() == pytest.approx(40.0)


def test_possible_and_achieved_improvements_are_measured_against_standing_alone():
	assert GAP.improvement_possible_watt_hours() == pytest.approx(80.0)
	assert GAP.improvement_achieved_watt_hours() == pytest.approx(40.0)


def test_the_share_achieved_is_achieved_over_possible():
	assert GAP.share_of_ideal_achieved() == pytest.approx(0.5)


def test_rules_as_good_as_the_ideal_achieve_the_whole_share():
	assert BenchmarkGap([50.0], [10.0], [10.0]).share_of_ideal_achieved() == pytest.approx(1.0)


def test_rules_that_save_nothing_achieve_none_of_it():
	assert BenchmarkGap([50.0], [50.0], [10.0]).share_of_ideal_achieved() == 0.0


def test_when_nothing_can_be_saved_the_share_is_one():
	assert BenchmarkGap([5.0], [5.0], [5.0]).share_of_ideal_achieved() == 1.0
