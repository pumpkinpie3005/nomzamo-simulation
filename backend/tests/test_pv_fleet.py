"""Checks PvFleet against hand calculations. A fleet of one house is the oracle."""

import numpy as np
import pytest

from backend.app.engine.pv_fleet import PvFleet


def test_one_panel_gives_rating_times_solar_factor():
	# 100 W panel at half the standard sunshine makes 50 W
	fleet = PvFleet(rated_peak_watts=[100.0])

	assert fleet.output_for(np.array([0.5])).tolist() == pytest.approx([50.0])


def test_no_sun_gives_no_power():
	fleet = PvFleet(rated_peak_watts=[100.0, 250.0])

	assert fleet.output_for(np.array([0.0, 0.0])).tolist() == [0.0, 0.0]


def test_each_house_uses_its_own_rating():
	fleet = PvFleet(rated_peak_watts=[100.0, 200.0, 300.0])

	output_watts = fleet.output_for(np.array([0.5, 0.5, 0.5]))

	assert output_watts.tolist() == pytest.approx([50.0, 100.0, 150.0])


def test_each_house_can_have_its_own_sunshine():
	# two houses with the same panel but one is in shade
	fleet = PvFleet(rated_peak_watts=[100.0, 100.0])

	assert fleet.output_for(np.array([1.0, 0.2])).tolist() == pytest.approx([100.0, 20.0])


def test_a_whole_year_of_factors_gives_a_year_of_output():
	# shape is (hours, houses) so the fleet never loops over houses
	fleet = PvFleet(rated_peak_watts=[100.0, 200.0])
	solar_factors = np.array([[0.0, 0.0], [0.5, 0.5], [1.0, 1.0]])

	output_watts = fleet.output_for(solar_factors)

	assert output_watts.shape == (3, 2)
	assert output_watts[2].tolist() == pytest.approx([100.0, 200.0])


def test_extra_derating_scales_the_output_down():
	fleet = PvFleet(rated_peak_watts=[100.0], system_derating_fraction=0.8)

	assert fleet.output_for(np.array([1.0])).tolist() == pytest.approx([80.0])


def test_default_derating_does_not_change_the_output():
	# solar profiles already include system losses (assumption C5)
	fleet = PvFleet(rated_peak_watts=[100.0])

	assert fleet.system_derating_fraction == 1.0


def test_count_is_the_number_of_houses():
	assert PvFleet(rated_peak_watts=[10.0, 20.0, 30.0]).count == 3


def test_rated_power_cannot_be_changed_from_outside():
	fleet = PvFleet(rated_peak_watts=[100.0])
	fleet.rated_peak_watts[0] = 999.0

	assert fleet.rated_peak_watts[0] == 100.0


def test_negative_rating_is_rejected_with_a_plain_message():
	with pytest.raises(ValueError, match="cannot be negative"):
		PvFleet(rated_peak_watts=[100.0, -5.0])


def test_wrong_number_of_factors_is_rejected():
	fleet = PvFleet(rated_peak_watts=[100.0, 200.0])

	with pytest.raises(ValueError, match="one solar factor per house"):
		fleet.output_for(np.array([0.5, 0.5, 0.5]))


def test_negative_solar_factor_is_rejected():
	fleet = PvFleet(rated_peak_watts=[100.0])

	with pytest.raises(ValueError, match="cannot be negative"):
		fleet.output_for(np.array([-0.1]))


def test_derating_must_be_a_fraction_above_zero_and_at_most_one():
	with pytest.raises(ValueError, match="between 0 and 1"):
		PvFleet(rated_peak_watts=[100.0], system_derating_fraction=1.5)
