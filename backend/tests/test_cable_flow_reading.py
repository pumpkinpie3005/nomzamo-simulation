"""Checks the single stress number that says how hard the cables are pushed."""

import pytest

from backend.app.engine.cable_flow_reading import CableFlowReading


def test_stress_is_the_loading_when_the_current_limit_is_reached_first():
	assert CableFlowReading(1.0, 0.8, 0.01).stress(0.05) == pytest.approx(0.8)


def test_stress_is_the_voltage_swing_over_its_limit_when_the_voltage_limit_is_reached_first():
	# a 6% swing against a 5% limit is 1.2 times too much
	assert CableFlowReading(1.0, 0.5, 0.06).stress(0.05) == pytest.approx(1.2)


def test_a_reading_with_nothing_flowing_has_no_stress():
	assert CableFlowReading(0.0, 0.0, 0.0).stress(0.05) == 0.0
