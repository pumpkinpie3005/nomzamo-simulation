"""Checks the DC converter between a house and the network (assumption D8)."""

import numpy as np
import pytest

from backend.app import defaults
from backend.app.engine.converter_model import ConverterModel

NINETY_PERCENT = ConverterModel(efficiency=0.9, standby_watts=0.5, rated_watts=100.0)


def test_a_converter_delivers_its_efficiency_times_the_power_put_in():
	assert NINETY_PERCENT.delivered_watts(50.0) == pytest.approx(45.0)


def test_two_converters_in_a_row_at_ninety_percent_deliver_eighty_one_percent():
	# the sending house's converter and the receiving house's converter (hand calculation)
	after_first = NINETY_PERCENT.delivered_watts(100.0)

	assert NINETY_PERCENT.delivered_watts(after_first) == pytest.approx(81.0)


def test_power_above_the_rating_is_not_passed_on():
	assert NINETY_PERCENT.delivered_watts(250.0) == pytest.approx(90.0)  # only 100 W goes in


def test_the_loss_is_whatever_goes_in_and_does_not_come_out():
	assert NINETY_PERCENT.loss_watts(50.0) == pytest.approx(5.0)
	assert NINETY_PERCENT.loss_watts(250.0) == pytest.approx(10.0)


def test_nothing_in_gives_nothing_out_and_no_loss():
	assert NINETY_PERCENT.delivered_watts(0.0) == 0.0
	assert NINETY_PERCENT.loss_watts(0.0) == 0.0


def test_the_input_needed_for_a_delivery_is_the_delivery_divided_by_the_efficiency():
	assert NINETY_PERCENT.input_watts_for(45.0) == pytest.approx(50.0)


def test_the_most_a_converter_can_deliver_is_its_rating_times_its_efficiency():
	assert NINETY_PERCENT.max_delivered_watts() == pytest.approx(90.0)


def test_input_for_a_delivery_gives_back_the_same_delivery_below_the_rating():
	wanted = np.array([0.0, 10.0, 45.0, 90.0])

	assert np.allclose(
		NINETY_PERCENT.delivered_watts(NINETY_PERCENT.input_watts_for(wanted)), wanted
	)


def test_standby_energy_is_the_standby_power_times_the_hours_it_is_connected():
	assert NINETY_PERCENT.standby_watt_hours(10.0) == pytest.approx(5.0)
	assert NINETY_PERCENT.standby_watt_hours(0.0) == 0.0


def test_a_whole_table_of_hours_and_houses_is_worked_out_at_once():
	power_in = np.array([[0.0, 50.0], [100.0, 200.0]])

	assert np.allclose(NINETY_PERCENT.delivered_watts(power_in), [[0.0, 45.0], [90.0, 90.0]])


def test_each_house_can_have_its_own_converter_numbers():
	mixed = ConverterModel(
		efficiency=[0.9, 0.8], standby_watts=[0.5, 1.0], rated_watts=[100.0, 50.0]
	)
	power_in = np.array([[100.0, 100.0]])

	assert np.allclose(mixed.delivered_watts(power_in), [[90.0, 40.0]])
	assert mixed.standby_watt_hours(2.0).tolist() == pytest.approx([1.0, 2.0])


def test_negative_power_is_refused_because_direction_belongs_to_the_network():
	with pytest.raises(ValueError, match="not negative"):
		NINETY_PERCENT.delivered_watts(-1.0)


@pytest.mark.parametrize(
	"efficiency, standby, rated",
	[
		(0.0, 0.5, 100.0),
		(1.01, 0.5, 100.0),
		(0.9, -0.1, 100.0),
		(0.9, 0.5, 0.0),
		(np.nan, 0.5, 100.0),
	],
)
def test_impossible_converter_numbers_are_refused(efficiency, standby, rated):
	with pytest.raises(ValueError):
		ConverterModel(efficiency, standby, rated)


def test_the_default_converter_uses_the_numbers_in_the_defaults_file():
	converter = ConverterModel.from_defaults()

	assert converter.delivered_watts(10.0) == pytest.approx(10.0 * defaults.CONVERTER_EFFICIENCY)
	assert converter.standby_watt_hours(1.0) == pytest.approx(defaults.CONVERTER_STANDBY_WATTS)


def test_power_sent_to_the_network_is_held_to_the_output_limit_and_power_drawn_to_the_input_rating():
	# 500 W rated at 0.9 efficiency delivers at most 450 W, but may draw 500 W
	converter = ConverterModel(0.9, 0.5, 500.0)

	assert converter.exceeds_rating([449.0, 451.0, -499.0, -501.0]).tolist() == [
		False,
		True,
		False,
		True,
	]


def test_the_rating_check_follows_each_houses_own_converter():
	converter = ConverterModel(1.0, 0.0, [100.0, 300.0])

	assert converter.exceeds_rating([[200.0, 200.0], [-200.0, -200.0]]).tolist() == [
		[True, False],
		[True, False],
	]


def test_power_exactly_at_the_rating_is_allowed():
	converter = ConverterModel(0.5, 0.0, 400.0)

	assert converter.exceeds_rating([200.0, -400.0]).tolist() == [False, False]


def test_the_efficiency_and_rating_can_be_read_back_as_copies():
	converter = ConverterModel(0.9, 0.5, [100.0, 300.0])

	converter.rated_watts[:] = 1.0
	converter.efficiency[...] = 1.0

	assert converter.rated_watts.tolist() == [100.0, 300.0]
	assert converter.efficiency.tolist() == 0.9
