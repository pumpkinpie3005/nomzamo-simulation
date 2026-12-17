"""Checks the service-target check and the sized fleets by hand."""

import numpy as np
import pytest

from backend.app.engine.sizing_check import SizingCheck
from backend.app.engine.sizing_verifier import SizingVerifier
from backend.app.engine.village_sizing import VillageSizing


def test_houses_are_counted_against_the_allowed_share():
	check = SizingCheck([0.0, 0.05, 0.06, 0.2], 0.05, 1e-6)

	assert check.meets_target.tolist() == [True, True, False, False]
	assert check.houses_meeting_target() == 2
	assert check.share_meeting_target() == pytest.approx(0.5)


def test_a_house_a_hair_over_the_target_is_allowed_by_the_tolerance_but_not_more():
	check = SizingCheck([0.05 + 5e-7, 0.05 + 2e-6], 0.05, 1e-6)

	assert check.meets_target.tolist() == [True, False]


def test_an_empty_village_meets_the_target():
	assert SizingCheck([], 0.05, 1e-6).share_meeting_target() == 1.0


def test_the_unmet_shares_handed_out_are_copies():
	check = SizingCheck([0.1], 0.05, 1e-6)
	check.unmet_fraction[:] = 0.0

	assert check.unmet_fraction.tolist() == [0.1]


def test_the_sized_fleets_have_the_chosen_sizes():
	sizing = VillageSizing([10.0, 20.0], [50.0, 100.0], [1.0, 2.0])

	assert sizing.pv_fleet().rated_peak_watts.tolist() == [10.0, 20.0]
	assert sizing.battery_fleet().stored_watt_hours.tolist() == [25.0, 50.0]


def test_the_verifier_measures_unmet_demand_by_simulation():
	# one house, 10 W of panel in a one-hour run with no sun and a 40 Wh load: its battery (100 Wh, half full, 20% minimum, 95% efficient) gives 30 x 0.95 = 28.5 Wh
	sizing = VillageSizing([10.0], [100.0], [1.0])
	check = SizingVerifier().check(sizing, np.array([[40.0]]), np.array([[0.0]]), 0.05)

	assert check.unmet_fraction[0] == pytest.approx(11.5 / 40.0)
	assert check.meets_target.tolist() == [False]


def test_a_house_with_no_demand_has_no_unmet_share():
	sizing = VillageSizing([10.0], [100.0], [1.0])
	check = SizingVerifier().check(sizing, np.array([[0.0]]), np.array([[0.0]]), 0.05)

	assert check.unmet_fraction.tolist() == [0.0]
