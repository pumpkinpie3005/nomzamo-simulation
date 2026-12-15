"""Checks the unit conversions used at the edges of the engine."""

import numpy as np
import pytest

from backend.app.engine import units


def test_watt_hours_to_kilowatt_hours():
	assert units.watt_hours_to_kilowatt_hours(1500.0) == pytest.approx(1.5)


def test_kilowatt_hours_to_watt_hours():
	assert units.kilowatt_hours_to_watt_hours(0.09) == pytest.approx(90.0)


def test_round_trip_returns_the_same_energy():
	energy_watt_hours = 237.0
	kilowatt_hours = units.watt_hours_to_kilowatt_hours(energy_watt_hours)

	assert units.kilowatt_hours_to_watt_hours(kilowatt_hours) == pytest.approx(energy_watt_hours)


def test_tariff_per_kilowatt_hour_becomes_tariff_per_watt_hour():
	# R2 per kWh is R0.002 per Wh
	assert units.rand_per_kilowatt_hour_to_rand_per_watt_hour(2.0) == pytest.approx(0.002)


def test_power_held_for_one_hour_is_the_same_number_of_watt_hours():
	assert units.energy_watt_hours_from_power(100.0, step_hours=1.0) == pytest.approx(100.0)


def test_power_held_for_half_an_hour_is_half_the_energy():
	assert units.energy_watt_hours_from_power(100.0, step_hours=0.5) == pytest.approx(50.0)


def test_conversions_work_on_arrays_of_houses():
	energy_watt_hours = np.array([500.0, 1000.0, 2500.0])

	kilowatt_hours = units.watt_hours_to_kilowatt_hours(energy_watt_hours)

	assert kilowatt_hours.tolist() == pytest.approx([0.5, 1.0, 2.5])
