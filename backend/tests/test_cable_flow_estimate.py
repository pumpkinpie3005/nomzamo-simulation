"""Checks the one-pass cable estimate on a root and one house on 100 m of cable (1.376 ohm out and back)."""

import numpy as np
import pytest

from backend.app.engine.cable_flow_estimate import CableFlowEstimate
from backend.tests.flow_examples import network_with_lengths


def estimate(step_hours=1.0):
	return CableFlowEstimate(network_with_lengths([-1, 0], [100.0]), 12.0, step_hours)


def test_12_watts_at_12_volts_is_one_amp_and_loses_i_squared_r():
	# I = 1 A, loss = 1 x 1.376 W for one hour, loading 1 / 22 of the safe current
	reading = estimate().of(np.array([0.0, 12.0]), np.array([0.0, 0.0]))

	assert reading.loss_watt_hours == pytest.approx(1.376)
	assert reading.worst_loading_fraction == pytest.approx(1.0 / 22.0)


def test_drawing_power_loses_the_same_as_injecting_it():
	reading = estimate().of(np.array([0.0, 0.0]), np.array([0.0, 12.0]))

	assert reading.loss_watt_hours == pytest.approx(1.376)


def test_a_current_at_the_safe_limit_has_a_loading_of_one():
	# 264 W at 12 V is 22 A
	reading = estimate().of(np.array([0.0, 264.0]), np.array([0.0, 0.0]))

	assert reading.worst_loading_fraction == pytest.approx(1.0)
	assert reading.loss_watt_hours == pytest.approx(22.0**2 * 1.376)


def test_a_half_hour_step_turns_energy_into_double_the_power():
	# 6 Wh in half an hour is 12 W, so the same 1 A; the loss lasts half an hour: 0.688 Wh
	reading = estimate(0.5).of(np.array([0.0, 6.0]), np.array([0.0, 0.0]))

	assert reading.loss_watt_hours == pytest.approx(0.688)
	assert reading.worst_loading_fraction == pytest.approx(1.0 / 22.0)


def test_nothing_traded_loses_nothing():
	reading = estimate().of(np.zeros(2), np.zeros(2))

	assert (reading.loss_watt_hours, reading.worst_loading_fraction) == (0.0, 0.0)
	assert reading.worst_voltage_swing_fraction == 0.0


def test_what_one_house_draws_cancels_what_its_neighbour_injects_before_the_root():
	# chain root - A - B, B injects 12 W and A draws 12 W: the cable to the root carries nothing
	chain = CableFlowEstimate(network_with_lengths([-1, 0, 1], [100.0, 100.0]), 12.0, 1.0)

	reading = chain.of(np.array([0.0, 0.0, 12.0]), np.array([0.0, 12.0, 0.0]))

	assert reading.loss_watt_hours == pytest.approx(1.376)
	assert reading.worst_loading_fraction == pytest.approx(1.0 / 22.0)


def test_the_voltage_swing_is_the_biggest_drop_to_the_root_as_a_share_of_the_bus():
	# 1 A over 1.376 ohm drops 1.376 V, which is 11.47% of 12 V; in a chain the drops add up
	one = estimate().of(np.array([0.0, 12.0]), np.array([0.0, 0.0]))
	chain = CableFlowEstimate(network_with_lengths([-1, 0, 1], [100.0, 100.0]), 12.0, 1.0)
	two = chain.of(np.array([0.0, 0.0, 12.0]), np.array([0.0, 0.0, 0.0]))

	assert one.worst_voltage_swing_fraction == pytest.approx(1.376 / 12.0)
	assert two.worst_voltage_swing_fraction == pytest.approx(2 * 1.376 / 12.0)


def test_a_drawing_house_swings_the_voltage_by_the_same_amount_as_an_injecting_one():
	drawing = estimate().of(np.array([0.0, 0.0]), np.array([0.0, 12.0]))

	assert drawing.worst_voltage_swing_fraction == pytest.approx(1.376 / 12.0)
