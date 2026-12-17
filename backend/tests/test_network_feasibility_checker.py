"""Checks the feasibility checker on two-node circuits whose answers were worked out by hand."""

import warnings

import pytest

from backend.app.engine.converter_model import ConverterModel
from backend.app.engine.electrical_limits import ElectricalLimits
from backend.app.engine.network_feasibility_checker import NetworkFeasibilityChecker
from backend.tests.flow_examples import network_with_lengths

BUS = 12.0


def checker(length_metres=100.0, bus=BUS, deviation=0.05, extra_low=50.0, rated=500.0):
	# a root and one house on one cable; 100 m of the 2.5 mm2 cable is 1.376 ohms out and back
	network = network_with_lengths([-1, 0], [length_metres])
	converters = ConverterModel(1.0, 0.0, rated)

	return NetworkFeasibilityChecker(
		network, bus, converters, ElectricalLimits(deviation, extra_low)
	)


def test_a_light_load_passes_every_check():
	# 1 W on 100 m settles at 11.884 V, which is 0.97% below the bus
	report = checker().check([[0.0, -1.0]])

	assert report.is_feasible()
	assert report.broken_rules() == []


def test_a_10_watt_load_on_a_long_cable_sags_past_the_band():
	# 10 W settles at 10.716 V, which is 10.7% below the bus and the limit is 5%
	report = checker().check([[0.0, -10.0]])

	assert report.broken_rules() == ["voltage band"]
	assert "10.7% off" in report.messages()[0]


def test_a_generator_pushes_the_voltage_up_and_that_counts_too():
	# 10 W sold from the house lifts it to 13.054 V, which is 8.8% above the bus
	report = checker().check([[0.0, 10.0]])

	assert report.broken_rules() == ["voltage band"]
	assert "8.8% off" in report.messages()[0]


def test_a_short_cable_with_too_much_current_breaks_only_the_cable_rule():
	# 300 W on 1 m settles at 11.6455 V and 25.76 A, which is 117% of the 22 A limit
	report = checker(length_metres=1.0).check([[0.0, -300.0]])

	assert report.broken_rules() == ["cable current"]
	assert "117%" in report.messages()[0]


def test_a_converter_too_small_for_the_power_is_caught():
	report = checker(length_metres=1.0, rated=100.0, deviation=1.0).check(
		[[0.0, -30.0], [0.0, -120.0]]
	)

	assert "converter rating" in report.broken_rules()
	assert "in 1 hour(s)" in report.messages()[-1]


def test_a_load_the_cable_cannot_deliver_is_a_collapse_and_still_gives_a_report():
	report = checker().check([[0.0, -40.0]])

	assert "power delivery" in report.broken_rules()
	assert "voltage collapses" in report.messages()[0]


def test_a_bus_voltage_above_the_extra_low_limit_is_flagged_even_with_no_load():
	report = checker(bus=60.0).check([[0.0, 0.0]])

	assert report.broken_rules() == ["bus voltage"]
	assert "60 V" in report.messages()[0]


def test_only_the_bad_hours_are_counted():
	report = checker().check([[0.0, -1.0], [0.0, -10.0], [0.0, -10.0], [0.0, -1.0]])

	assert "1 node(s)" in report.messages()[0]
	assert "in 2 hour(s)" in report.messages()[0]


def test_a_cable_just_over_its_safe_current_is_caught_and_just_under_is_not():
	# 270 W on 1 m is 23.11 A, 105% of the 22 A limit; 250 W is 21.36 A, 97%
	assert "105%" in checker(length_metres=1.0).check([[0.0, -270.0]]).messages()[0]
	assert checker(length_metres=1.0).check([[0.0, -250.0]]).is_feasible()


def star_checker(lengths):
	# a root hub (not a house) with two houses on cables of the given lengths
	network = network_with_lengths([2, 2, -1], lengths, house_count=2)
	converters = ConverterModel(1.0, 0.0, 500.0)

	return NetworkFeasibilityChecker(network, BUS, converters, ElectricalLimits(0.05, 50.0))


def test_the_report_names_the_node_with_the_worst_cable_loading():
	report = star_checker([1.0, 1.0]).check([[-100.0, -300.0, 0.0]])

	assert "1 cable segment(s)" in report.messages()[0]
	assert "cable to node 1 " in report.messages()[0]


def test_the_report_names_the_node_with_the_worst_voltage():
	report = star_checker([1.0, 100.0]).check([[-1.0, -10.0, 0.0]])

	assert "Worst: node 1 is 10.7% off" in report.messages()[0]


def test_power_at_a_junction_is_not_held_to_a_house_converter_rating():
	report = star_checker([100.0, 100.0]).check([[-1.0, -1.0, 9999.0]])

	assert report.is_feasible()


def test_reminders_about_what_cannot_be_calculated_are_always_given():
	report = checker().check([[0.0, -1.0]])
	text = " ".join(report.reminders())

	assert report.is_feasible()
	assert "SANS 10142-1" in text
	assert "legal advice" in text
	assert "IEC TS 61200-101" in text


@pytest.mark.parametrize("length", [1.0, 100.0])
def test_the_checker_never_changes_the_power_it_is_given(length):
	power = [[0.0, -5.0]]

	checker(length_metres=length).check(power)

	assert power == [[0.0, -5.0]]


def test_the_cable_message_counts_hours_and_segments_separately():
	report = checker(length_metres=1.0).check([[0.0, -300.0], [0.0, -300.0], [0.0, -1.0]])

	assert "1 cable segment(s)" in report.messages()[0]
	assert "in 2 hour(s)" in report.messages()[0]


def test_a_load_that_loses_too_much_in_the_cables_is_flagged_when_a_loss_limit_is_set():
	# 10 W on the 100 m cable of 1.376 ohms settles at 10.716 V: 0.933 A, so 1.376 x 0.933^2 = 1.198 W is lost
	# and the root feeds in 11.198 W, a loss of 10.7%; with a 20% limit that passes and with 5% it does not
	network = network_with_lengths([-1, 0], [100.0])
	converters = ConverterModel(1.0, 0.0, 500.0)
	wide = ElectricalLimits(0.5, 50.0, max_loss_fraction=0.2)
	tight = ElectricalLimits(0.5, 50.0, max_loss_fraction=0.05)

	assert (
		NetworkFeasibilityChecker(network, BUS, converters, wide)
		.check([[0.0, -10.0]])
		.is_feasible()
	)
	report = NetworkFeasibilityChecker(network, BUS, converters, tight).check([[0.0, -10.0]])
	assert report.broken_rules() == ["cable loss"]
	assert "10.7%" in report.messages()[0]


def test_the_loss_is_not_limited_unless_a_limit_is_given():
	network = network_with_lengths([-1, 0], [100.0])
	limits = ElectricalLimits(0.5, 50.0)

	assert limits.max_loss_fraction is None
	assert (
		NetworkFeasibilityChecker(network, BUS, ConverterModel(1.0, 0.0, 500.0), limits)
		.check([[0.0, -10.0]])
		.is_feasible()
	)


def test_a_loss_limit_outside_zero_to_one_is_refused():
	with pytest.raises(ValueError, match="cable loss"):
		ElectricalLimits(0.05, 50.0, max_loss_fraction=0.0)


def test_an_idle_network_has_nothing_to_lose_and_raises_no_warning():
	# nothing is fed in, so there is no share to work out
	network = network_with_lengths([-1, 0], [100.0])
	limits = ElectricalLimits(0.05, 50.0, max_loss_fraction=0.05)
	checker = NetworkFeasibilityChecker(network, BUS, ConverterModel(1.0, 0.0, 500.0), limits)

	with warnings.catch_warnings():
		warnings.simplefilter("error")
		report = checker.check([[0.0, 0.0]])

	assert report.is_feasible()
