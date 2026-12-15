"""Checks one kind of cable against hand calculations (assumption D3)."""

import numpy as np
import pytest

from backend.app.engine.cable_type import CableType

# copper has 0.0172 ohm per mm2 per metre, so 2.5 mm2 gives 0.00688 ohm per metre
COPPER = CableType("copper 2.5 mm2", "copper", 2.5, 0.0172, 22.0, 18.0, resistance_factor=1.0)


def test_resistance_per_metre_is_resistivity_divided_by_cross_section():
	assert COPPER.resistance_ohms_per_metre() == pytest.approx(0.00688)


def test_the_loop_resistance_counts_the_way_out_and_the_way_back():
	# 100 m out and 100 m back: 2 x 100 x 0.00688 = 1.376 ohm
	assert COPPER.loop_resistance_ohms(100.0) == pytest.approx(1.376)


def test_ten_amps_over_100_metres_drops_13_76_volts_and_loses_137_6_watts():
	assert COPPER.voltage_drop_volts(10.0, 100.0) == pytest.approx(13.76)
	assert COPPER.loss_watts(10.0, 100.0) == pytest.approx(137.6)


def test_current_in_either_direction_gives_the_same_loss_and_drop_size():
	assert COPPER.loss_watts(-10.0, 100.0) == pytest.approx(137.6)
	assert COPPER.voltage_drop_volts(-10.0, 100.0) == pytest.approx(13.76)


def test_the_warm_factor_raises_resistance_in_proportion():
	warm = CableType("w", "copper", 2.5, 0.0172, 22.0, 18.0, resistance_factor=1.1)

	assert warm.loop_resistance_ohms(100.0) == pytest.approx(1.376 * 1.1)


def test_a_thicker_cable_of_the_same_metal_has_proportionally_less_resistance():
	thick = CableType("t", "copper", 10.0, 0.0172, 52.0, 65.0, resistance_factor=1.0)

	assert thick.resistance_ohms_per_metre() == pytest.approx(
		COPPER.resistance_ohms_per_metre() / 4
	)


def test_the_cost_of_a_run_is_the_price_per_metre_times_the_length():
	assert COPPER.cost_rand(100.0) == pytest.approx(1800.0)


def test_many_lengths_and_currents_can_be_worked_out_together():
	lengths = np.array([50.0, 100.0])
	currents = np.array([[10.0, 10.0], [5.0, 20.0]])

	assert COPPER.loss_watts(currents, lengths).shape == (2, 2)
	assert COPPER.loss_watts(currents, lengths)[0, 1] == pytest.approx(137.6)


@pytest.mark.parametrize(
	"area, resistivity, max_current, cost, factor",
	[
		(0.0, 0.0172, 22.0, 18.0, 1.0),
		(2.5, 0.0, 22.0, 18.0, 1.0),
		(2.5, 0.0172, 0.0, 18.0, 1.0),
		(2.5, 0.0172, 22.0, -1.0, 1.0),
		(2.5, 0.0172, 22.0, 18.0, 0.0),
	],
)
def test_impossible_cable_numbers_are_refused(area, resistivity, max_current, cost, factor):
	with pytest.raises(ValueError):
		CableType("bad", "copper", area, resistivity, max_current, cost, resistance_factor=factor)
