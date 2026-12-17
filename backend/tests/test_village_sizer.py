"""Checks cohort and per-house sizing on a village of three houses: two light users and one heavy user."""

import numpy as np
import pytest

from backend.app.engine.cohort_sizing_optimiser import CohortSizingOptimiser
from backend.app.engine.cost_assumptions import CostAssumptions
from backend.app.engine.sizing_mode import SizingMode
from backend.app.engine.sizing_verifier import SizingVerifier
from backend.app.engine.village_sizer import VillageSizer

HOURS = 48
HOUR_OF_DAY = np.arange(HOURS) % 24
SUN_SHAPE = np.clip(np.sin((HOUR_OF_DAY - 6) / 12 * np.pi), 0.0, None)
SUN = np.tile(SUN_SHAPE[:, None], (1, 3))
DEMAND = np.column_stack([np.full(HOURS, 4.0), np.full(HOURS, 4.0), np.full(HOURS, 12.0)])
SAME_COHORT = ["a", "a", "a"]


def sizer(mode):
	return VillageSizer(CohortSizingOptimiser(CostAssumptions()), mode)


def test_in_cohort_mode_every_house_of_a_cohort_gets_the_same_size():
	sizing = sizer(SizingMode.COHORT).size(DEMAND, SUN, SAME_COHORT)

	assert len(set(sizing.panel_watts.round(9))) == 1
	assert len(set(sizing.battery_watt_hours.round(9))) == 1


def test_in_house_mode_the_heavy_user_gets_more_than_the_light_users():
	sizing = sizer(SizingMode.HOUSE).size(DEMAND, SUN, SAME_COHORT)

	assert sizing.panel_watts[0] == pytest.approx(sizing.panel_watts[1])
	assert sizing.panel_watts[2] == pytest.approx(3 * sizing.panel_watts[0], rel=1e-4)
	assert sizing.battery_watt_hours[2] == pytest.approx(3 * sizing.battery_watt_hours[0], rel=1e-4)


def test_two_cohorts_are_sized_separately_in_cohort_mode():
	sizing = sizer(SizingMode.COHORT).size(DEMAND, SUN, ["light", "light", "heavy"])

	assert sizing.panel_watts[2] > sizing.panel_watts[0]
	assert sizing.panel_watts[0] == pytest.approx(sizing.panel_watts[1])


def test_the_cohort_average_leaves_the_heavy_user_short_but_per_house_sizing_does_not():
	verifier = SizingVerifier()
	by_cohort = sizer(SizingMode.COHORT).size(DEMAND, SUN, SAME_COHORT)
	by_house = sizer(SizingMode.HOUSE).size(DEMAND, SUN, SAME_COHORT)
	cohort_check = verifier.check(by_cohort, DEMAND, SUN)
	house_check = verifier.check(by_house, DEMAND, SUN)

	assert cohort_check.meets_target.tolist() == [True, True, False]
	assert house_check.meets_target.tolist() == [True, True, True]
	assert house_check.share_meeting_target() == 1.0


def test_per_house_sizing_costs_more_than_the_average_when_a_house_is_heavy_but_nobody_is_short():
	by_cohort = sizer(SizingMode.COHORT).size(DEMAND, SUN, SAME_COHORT)
	by_house = sizer(SizingMode.HOUSE).size(DEMAND, SUN, SAME_COHORT)

	assert by_house.total_annual_cost_rand() > by_cohort.total_annual_cost_rand()


def test_the_mode_can_be_given_as_a_word():
	assert sizer("house").size(DEMAND, SUN, SAME_COHORT).panel_watts.size == 3


def test_an_unknown_mode_is_refused():
	with pytest.raises(ValueError):
		sizer("street")


def test_the_total_cost_is_the_sum_of_the_houses():
	sizing = sizer(SizingMode.HOUSE).size(DEMAND, SUN, SAME_COHORT)

	assert sizing.total_annual_cost_rand() == pytest.approx(sizing.annual_cost_rand.sum())


def test_misshapen_inputs_are_refused():
	with pytest.raises(ValueError, match="one cohort label per house"):
		sizer(SizingMode.COHORT).size(DEMAND, SUN, ["a", "b"])


def test_the_arrays_handed_out_are_copies():
	sizing = sizer(SizingMode.HOUSE).size(DEMAND, SUN, SAME_COHORT)
	before = sizing.panel_watts.tolist()
	sizing.panel_watts[:] = 0.0
	sizing.battery_watt_hours[:] = 0.0
	sizing.annual_cost_rand[:] = 0.0

	assert sizing.panel_watts.tolist() == before
